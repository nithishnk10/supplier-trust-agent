import streamlit as st

from agents.supplier_agent import SupplierAgent

st.set_page_config(page_title="Supplier Trust Agent", layout="wide")

st.title("🏢 AI Supplier Trust Agent")

st.markdown("""
### Supplier Verification & Trust Assessment

This application uses AI to analyze publicly available business information from multiple trusted online sources.
It verifies supplier identity, evaluates business credibility, and generates a comprehensive trust assessment
to support supplier evaluation and procurement decisions.
""")

st.info(
    "💡 Enter a supplier or company name below to generate an AI-powered supplier verification report."
)


agent = SupplierAgent()



st.markdown("## 🔍 Search Supplier")

st.write(
    "Enter the name of the supplier or company you would like to verify. "
    "The AI will collect publicly available business information, "
    "cross-reference multiple sources, and generate a comprehensive supplier verification report."
)

company_name = st.text_input(
    "Supplier / Company Name",
    placeholder="e.g., Tata Steel, JSW Steel, Shri Mahaveer Art & Craft"
)

verify = st.button(
    "🔎 Generate Supplier Verification Report",
    use_container_width=True
)

if verify:

    if not company_name.strip():
        st.warning("Please enter a company name.")
        st.stop()

    with st.spinner("Verifying supplier..."):

      try:
          result = agent.verify(company_name)

      except ValueError as e:
          st.error(str(e))
          st.stop()
    company = result["company"]
    report = result["report"]

    from datetime import datetime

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

    if score >= 80:
        trust_level = "🟢 High Trust"
        recommendation = (
            "The supplier demonstrates a strong digital presence with multiple "
            "verified business indicators. The available evidence suggests a "
            "high level of business credibility."
        )

    elif score >= 50:
        trust_level = "🟡 Medium Trust"
        recommendation = (
            "The supplier appears to be a legitimate business, however some "
            "important operational or compliance information could not be "
            "independently verified."
        )

    else:
        trust_level = "🔴 Low Trust"
        recommendation = (
            "Only limited information could be verified from publicly available "
            "sources. Additional due diligence is recommended before engaging "
            "with this supplier."
        )


    st.markdown("## Executive Summary")

    col1, col2 = st.columns([2,1])

    with col1:

        st.markdown(f"**Supplier Name**  \n{company_name}")

        st.markdown(f"**Official Website**  \n{company['website']}")

        st.markdown(f"**Verification Status**  \n{report.verification_status}")

    with col2:

        st.metric("Overall Trust Score", f"{score}/100")

    st.markdown("---")

    st.markdown("## ⭐ Trust Assessment")

    st.info(
        f"""
    ### {trust_level}

    **Overall Assessment**

    {recommendation}

    **Procurement Recommendation**

    Use this report as an initial supplier evaluation.
    Business information that could not be verified
    should be confirmed directly with the supplier
    before procurement or onboarding.
    """
    )

    st.markdown("## AI Assessment")

    st.write(report.summary)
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

    # Contact columns...

    st.markdown("## 📦 Products & Services")

    st.write(
        "The following products and services were identified from the supplier's "
        "website and other publicly available business directories."
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### 🌐 Official Website")

        st.write(company["website"])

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
                st.info(
                    "No products could be identified from the available sources."
                )

    with col2:

        with st.expander("🛠 Services", expanded=True):

            if report.services:

                for service in report.services:
                    st.markdown(f"✅ {service}")

            else:
                st.info(
                    "No business services could be verified."
                )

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

        st.info(
            "No publicly identifiable online business profiles were found."
        )


    st.markdown("## ⚠ Information Requiring Additional Verification")

    st.write(
        "The following business information could not be confidently verified "
        "using publicly available sources."
    )

    if report.missing_information:

        for item in report.missing_information:
            st.warning(item)

    else:

        st.success(
            "No significant information gaps were identified."
        )

    st.info(
        "Missing information does not necessarily indicate that the supplier "
        "is unreliable. Additional documentation may be requested during "
        "supplier onboarding."
    )

    st.markdown("## 🤖 Final AI Recommendation")

    if report.trust_score >= 80:

        st.success("""
    The supplier demonstrates a strong online business presence and multiple
    verified business indicators.

    Overall Recommendation:
    Suitable for preliminary supplier onboarding.
    Standard procurement verification is still recommended.
    """)

    elif report.trust_score >= 50:

        st.warning("""
    The supplier appears to be legitimate; however,
    some operational information could not be independently verified.

    Overall Recommendation:
    Proceed with additional due diligence before procurement.
    """)

    else:

        st.error("""
    Only limited public information could be verified.

    Overall Recommendation:
    Request business documents, certifications,
    and operational details before considering
    this supplier.
    """)