class EvidenceBuilder:

    @staticmethod
    def build(company_name, search_data, website_data):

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
{website_data.get("text", "")[:5000]}

Emails:
{", ".join(website_data.get("emails", []))}

Phones:
{", ".join(website_data.get("phones", []))}

Social Links:
{", ".join(website_data.get("social_links", []))}

Contact Page:
{website_data.get("contact_page", "")}
"""

        return evidence.strip()