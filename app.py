import streamlit as st
from datetime import datetime

from agents.supplier_agent import SupplierAgent
from services.apify_service import SearchTechnicalError

st.set_page_config(page_title="Supplier Trust Agent", layout="wide")

st.title("🏢 AI Supplier Capability & Compliance Verifier")

st.markdown("""
### Supplier Verification & Trust Assessment

This application uses AI to analyze publicly available business information from multiple trusted online sources.
It verifies supplier identity, evaluates business capability and compliance, checks for public reputation
signals, and generates a comprehensive trust assessment to support supplier evaluation and procurement decisions.
""")

st.info(
    "💡 Enter a supplier or company name below to generate an AI-powered supplier verification report."
)


@st.cache_resource
def get_agent():
    return SupplierAgent()


agent = get_agent()

if "results_cache" not in st.session_state:
    # FIX: Streamlit reruns the whole script on every interaction. Without
    # caching, hitting the button and any later widget interaction (or a
    # slow rerun) could kick off a second agent.verify() call for the
    # same company - which is exactly what the Apify logs showed
    # (near-duplicate runs firing seconds apart for the same query).
    # Results are now cached per company name so the pipeline only runs
    # once unless the user explicitly asks to re-run it.
    st.session_state.results_cache = {}


st.markdown("## 🔍 Search Supplier")

st.write(
    "Enter the name of the supplier or company you would like to verify. "
    "The AI will collect publicly available business information, "
    "cross-reference multiple sources, and generate a comprehensive supplier verification report."
)

company_name = st.text_input(
    "Supplier / Company Name",
    placeholder="e.g., Bharat Industrial Supplier, Grasim Industries Limited, Shri Mahaveer Art & Craft"
)

col_a, col_b = st.columns([3, 1])

with col_a:
    verify = st.button(
        "🔎 Generate Supplier Verification Report",
        use_container_width=True
    )

with col_b:
    force_refresh = st.button(
        "♻️ Re-verify (ignore cache)",
        use_container_width=True
    )

if verify or force_refresh:

    if not company_name.strip():
        st.warning("Please enter a company name.")
        st.stop()

    cache_key = company_name.strip().lower()

    if force_refresh and cache_key in st.session_state.results_cache:
        del st.session_state.results_cache[cache_key]

    if cache_key not in st.session_state.results_cache:

        with st.spinner("Verifying supplier..."):

            try:
                result = agent.verify(company_name)
                st.session_state.results_cache[cache_key] = result

            except SearchTechnicalError as e:
                # The search provider itself kept erroring out (not a
                # clean "zero results" response) - this is a temporary
                # provider issue, not evidence about the company, so say
                # so plainly and point at the retry button rather than
                # showing a bare exception.
                st.error(
                    "⚠️ The search provider is currently having technical issues and "
                    "could not return results after multiple attempts. This does not "
                    "mean the company couldn't be found - it means the search itself "
                    "failed. Please wait a moment and click '♻️ Re-verify' to try again."
                )
                st.caption(str(e))
                st.stop()

            except ValueError as e:
                st.error(str(e))
                st.stop()

    else:
        st.info("Showing a cached result for this company. Use 'Re-verify' to run it again.")

result = st.session_state.results_cache.get(company_name.strip().lower())

if result:

    company = result["company"]
    report = result["report"]

    st.success("✅ Supplier verification completed successfully.")

    st.markdown("---")

    st.title("📋 Supplier Verification Report")

    st.caption(
        f"Generated on {datetime.now().strftime('%d %B %Y, %I:%M %p')}"
    )

    st.write(
        "This report presents an AI-generated assessment of the supplier using "
        "publicly available information collected from multiple trusted online sources. "
        "The analysis evaluates business identity, digital presence, contact details, "
        "products, services, compliance information, and other publicly available evidence "
        "to support supplier due diligence."
    )

    score = report.trust_score

    st.markdown("## Executive Summary")

    col1, col2 = st.columns([2, 1])

    with col1:

        st.markdown(f"**Supplier Name**  \n{company_name}")
        st.markdown(f"**Official Website**  \n{report.website or 'Not identified'}")
        st.caption(f"Website identification confidence: {report.official_website_confidence}")
        st.markdown(f"**Verification Status**  \n{report.verification_status}")

    with col2:

        st.metric("Overall Trust Score", f"{score}/100")

    st.markdown("---")

    # NEW: verification badges (these fields existed before but were
    # always "Not Verified" placeholders - now they reflect real
    # evidence, which is the actual point of a capability & compliance
    # verifier).
    st.markdown("## 🧾 Verification Breakdown")

    badge_cols = st.columns(5)

    badges = [
        ("Identity", report.identity_verification),
        ("Capability", report.capability_verification),
        ("Compliance", report.compliance_verification),
        ("Business", report.business_verification),
        ("Digital Presence", report.digital_presence_verification),
    ]

    for col, (label, value) in zip(badge_cols, badges):
        with col:
            if value == "Verified":
                st.success(f"**{label}**\n\n{value}")
            elif value == "Partially Verified":
                st.warning(f"**{label}**\n\n{value}")
            else:
                st.error(f"**{label}**\n\n{value}")

    st.markdown("---")

    st.markdown("## 🤖 AI Assessment")

    st.write(report.ai_assessment or report.summary)
    st.markdown("---")

    st.markdown("## 🏢 Company Profile")

    st.write(
        "This section summarizes the supplier's publicly available business profile. "
        "The information below has been consolidated from multiple online sources "
        "and represents the AI's understanding of the supplier's operations."
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### Business Type")

        st.write(
            report.business_type
            if report.business_type
            else "The business type could not be determined from the available information."
        )

    with col2:

        st.markdown("### Production Capacity")

        st.write(
            report.production_capacity
            if report.production_capacity
            else "Production capacity could not be verified from publicly available sources."
        )

    st.markdown("### Manufacturing / Factory Locations")

    if report.factory_locations:

        for location in report.factory_locations:
            st.write(f"• {location}")

    else:

        st.info(
            "No manufacturing or factory locations could be independently verified."
        )

    st.markdown("## 📞 Business Contact Details")

    st.write(
        "The following contact information was identified during the supplier "
        "verification process using publicly available business sources."
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### 🌐 Official Website")
        st.write(report.website or "Not identified")
        st.caption(f"Identification confidence: {report.official_website_confidence}")

        st.markdown("### 📧 Business Email")

        if report.email:
            st.success(report.email)
        else:
            st.info(
                "No publicly verifiable business email address was identified."
            )

    with col2:

        st.markdown("### 📞 Phone Number")

        if report.phone:
            st.success(report.phone)
        else:
            st.info(
                "No publicly verifiable business phone number was identified."
            )

        st.markdown("### 📍 Business Address")

        if report.address:
            st.success(report.address)
        else:
            st.info(
                "Business address could not be verified from publicly available sources."
            )

    st.markdown("## 📦 Products & Services")

    st.write(
        "The following products and services were identified from the supplier's "
        "website and other publicly available business directories."
    )

    col1, col2 = st.columns(2)

    with col1:

        with st.expander("📦 Products", expanded=False):

            if report.products:
                for product in report.products:
                    st.markdown(f"✅ {product}")
            else:
                st.info("No products could be identified from the available sources.")

    with col2:

        with st.expander("🛠 Services", expanded=True):

            if report.services:
                for service in report.services:
                    st.markdown(f"✅ {service}")
            else:
                st.info("No business services could be verified.")

    st.markdown("## ✅ Compliance Information")

    st.write(
        "The supplier was evaluated for publicly available certifications, "
        "registrations, and other compliance-related information."
    )

    if report.certifications:

        st.success(
            "The following certifications or registrations were identified during verification."
        )

        for cert in report.certifications:
            st.markdown(f"✅ **{cert}**")

    else:

        st.warning(
            "No certifications or compliance registrations could be verified from "
            "the available public sources."
        )

    st.info(
        "Business-critical certifications should be verified directly with the "
        "supplier before procurement or onboarding."
    )

    # Reputation section - now shows structured, entity-checked,
    # credibility-weighted signals instead of raw unverified keywords.
    # This directly implements audit item 13: clearly distinguish
    # "no evidence" from "potential mention" from "verified evidence".
    st.markdown("## 🚩 Public Reputation Signals")

    st.write(
        "The AI searched publicly available sources for reputation-related mentions "
        "(fraud, lawsuits, bankruptcy, sanctions, etc.) and checked each result for "
        "whether it actually refers to this company, from a credible source, before "
        "treating it as evidence."
    )

    verified_signals = [s for s in report.reputation_signals if s.get("verified")]
    potential_signals = [s for s in report.reputation_signals if not s.get("verified")]

    if verified_signals:
        st.error(f"⚠️ {len(verified_signals)} verified negative reputation signal(s) found:")
        for s in verified_signals:
            st.markdown(
                f"**{', '.join(s['matched_keywords']).title()}** — severity: {s['severity']}, "
                f"confidence: {s['evidence_confidence']}  \n"
                f"Source: [{s['source']}]({s['url']}) (credibility: {s['source_credibility']})  \n"
                f"> {s['snippet']}"
            )

    if potential_signals:
        st.warning(f"🔎 {len(potential_signals)} potential (unverified) mention(s) found — for manual review only, not scored as confirmed:")
        for s in potential_signals:
            st.markdown(
                f"**{', '.join(s['matched_keywords']).title()}** — entity match: {s['entity_match_confidence']}, "
                f"source credibility: {s['source_credibility']}  \n"
                f"Source: [{s['source']}]({s['url']})  \n"
                f"> {s['snippet']}"
            )

    if not verified_signals and not potential_signals:
        st.success("✓ No significant negative reputation evidence found in the searched public sources.")

    st.markdown("## Business Strengths")

    st.write(
        "The following positive indicators were identified during the supplier verification process."
    )

    if report.strengths:
        for item in report.strengths:
            st.success(item)
    else:
        st.info("No strengths identified.")

    st.markdown("## 🌐 Online Presence")
    st.write(
        "The following publicly accessible business profiles or online resources "
        "were identified during supplier verification."
    )

    if report.social_links:

        unique_links = list(dict.fromkeys(report.social_links))

        for link in unique_links[:5]:
            st.markdown(f"🔗 {link}")

    else:

        st.info("No publicly identifiable online business profiles were found.")

    st.markdown("## ⚠ Information Requiring Additional Verification")

    st.write(
        "The following business information could not be confidently verified "
        "using publicly available sources."
    )

    if report.additional_verification:
        for item in report.additional_verification:
            with st.expander(f"⚠️ {item['field']}"):
                st.markdown(f"**Why it matters:** {item['why_it_matters']}")
                st.markdown(f"**What to request:** {item['request']}")
    else:
        st.success("No significant information gaps were identified.")

    st.info(
        "Missing information does not necessarily indicate that the supplier "
        "is unreliable. Additional documentation may be requested during "
        "supplier onboarding."
    )

    st.markdown("## 🤖 Final Recommendation")

    recommendation_style = {
        "STRONGLY_RECOMMENDED": st.success,
        "RECOMMENDED": st.success,
        "CONDITIONAL_APPROVAL": st.warning,
        "HIGH_RISK": st.error,
        "NOT_RECOMMENDED": st.error,
    }
    style_fn = recommendation_style.get(report.recommendation, st.warning)

    reasons_md = "\n".join(f"- {r}" for r in report.recommendation_reasons) or "- No specific reasons recorded."
    actions_md = "\n".join(f"- {a}" for a in report.required_actions) or "- None."

    style_fn(f"""
**Recommendation: {report.recommendation.replace('_', ' ').title()}**

**Reasons**
{reasons_md}

**Required / Recommended Actions**
{actions_md}
""")