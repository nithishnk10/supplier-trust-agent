class EvidenceBuilder:
    """
    Builds the evidence block for the FACTUAL EXTRACTION prompt only
    (company profile: contact info, products, certifications, etc.).

    Reputation is deliberately NOT included here anymore. Audit item 1
    flagged that handing the LLM a blob of raw "fraud OR lawsuit OR
    scam ..." search snippets and asking it to "only note it if
    relevant" was exactly how unrelated/generic negative keywords ended
    up influencing the report. Reputation is now scored entirely by
    ReputationService + TrustEngine (deterministic, entity-matched,
    credibility-weighted) - see agents/supplier_agent.py - and narrated
    afterwards by AssessmentService from the already-computed structured
    result, never from this raw text.
    """

    @staticmethod
    def build(company_name, search_data, website_data):

        address_candidates = website_data.get("address_candidates", [])

        address_block = (
            "\n".join(f"- {c}" for c in address_candidates)
            if address_candidates
            else "None detected"
        )

        evidence = f"""
========================
COMPANY
========================

Name:
{company_name}


========================
GOOGLE SEARCH
========================

Title:
{search_data.get("title", "")}

Snippet:
{search_data.get("snippet", "")}

URL:
{search_data.get("url", "")}


========================
WEBSITE
========================

Title:
{website_data.get("title", "")}

Content:
{website_data.get("text", "")[:6000]}

Emails:
{", ".join(website_data.get("emails", []))}

Phones:
{", ".join(website_data.get("phones", []))}

Social Links:
{", ".join(website_data.get("social_links", []))}

Contact Page:
{website_data.get("contact_page", "")}

Auto-detected address candidates (verify against Content above before using):
{address_block}
"""

        return evidence.strip()
