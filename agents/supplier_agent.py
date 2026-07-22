from services.apify_service import ApifyService
from services.web_scraper import WebScraper
from services.evidence_builder import EvidenceBuilder
from chains.verification_chain import VerificationChain
from scoring.trust_engine import TrustEngine

from models.verification_report import VerificationReport


class SupplierAgent:

    def __init__(self):
        self.search_service = ApifyService()
        self.scraper = WebScraper()
        self.verification_chain = VerificationChain()
        self.trust_engine = TrustEngine()

    def verify(self, company_name: str):

        company = self.search_service.search_company(company_name)


        if not company:
            raise ValueError(f"No company found for '{company_name}'.")

        website_sources = []

        skip_domains = [
            # Social
            "linkedin.com",
            "facebook.com",
            "instagram.com",
            "twitter.com",
            "youtube.com",

            # News
            "hindustantimes.com",
            "timesofindia.com",
            "thehindu.com",
            "indianexpress.com",
            "economictimes.com",
            "business-standard.com",

            # Finance
            "screener.in",
            "moneycontrol.com",

            # Jobs
            "glassdoor.com",
            "indeed.com",
            "naukri.com",

            # App stores
            "play.google.com",

            # Government
            ".gov.in",

            # Wikipedia
            "wikipedia.org",
        ]

        processed_domains = set()
        for source in company["sources"]:

            from urllib.parse import urlparse

            domain = urlparse(source["website"]).netloc.lower()

            if domain.startswith("www."):
                domain = domain[4:]

            title = source["title"].lower()

            ignore = {
                "and",
                "the",
                "company",
                "private",
                "limited",
                "ltd",
                "works",
                "industries",
                "enterprise",
                "enterprises",
                "traders",
            }

            company_words = [
                word.lower()
                for word in company_name.split()
                if len(word) > 2 and word.lower() not in ignore
            ]

            matches = sum(
                word in title or word in domain
                for word in company_words
            )

            if matches < 2:
                continue

            if domain in processed_domains:
                continue

            processed_domains.add(domain)

            if any(domain in source["website"].lower() for domain in skip_domains):
                continue

            if source["website"].lower().endswith(".pdf"):
                continue

            url = source["website"].lower()

            if any(keyword in url for keyword in [
                "career",
                "careers",
                "jobs",
                "job-application",
                "current-openings",
            ]):
                continue

            data = self.scraper.scrape(source["website"])

            if data.get("error"):
                print(f"Skipping failed scrape: {source['website']}")
                continue

            if "indiamart.com" in url:
                source_type = "marketplace"

            elif "tradeindia.com" in url:
                source_type = "marketplace"

            elif "b2bmap.com" in url:
                source_type = "marketplace"

            elif "mayoworld.com" in url:
                source_type = "marketplace"

            elif "zaubacorp.com" in url:
                source_type = "registry"

            elif "trustindex.io" in url:
                source_type = "review"

            elif "linktr.ee" in url:
                source_type = "social"

            elif "localo.site" in url:
                source_type = "review"

            else:
                source_type = "official"

            website_sources.append({
                "source": source["title"],
                "url": source["website"],
                "type": source_type,
                "data": data
            })

        
        merged_website_data = {
            "title": "",
            "text": "",
            "emails": [],
            "phones": [],
            "social_links": [],
            "contact_page": None,
        }

        for source in website_sources:
            data = source["data"]

            merged_website_data["title"] += data.get("title", "") + "\n"

            merged_website_data["text"] += f"""

==================================================
SOURCE TITLE:
{source["source"]}

SOURCE TYPE:
{source["type"]}

SOURCE URL:
{source["url"]}

PAGE TITLE:
{data.get("title", "")}

CONTENT:
{data.get("text", "")}

==================================================

"""

            merged_website_data["emails"].extend(data.get("emails", []))
            merged_website_data["phones"].extend(data.get("phones", []))
            merged_website_data["social_links"].extend(data.get("social_links", []))

            if not merged_website_data["contact_page"]:
                merged_website_data["contact_page"] = data.get("contact_page")

        merged_website_data["emails"] = list(set(merged_website_data["emails"]))
        merged_website_data["phones"] = list(set(merged_website_data["phones"]))
        merged_website_data["social_links"] = list(set(merged_website_data["social_links"]))


        evidence = EvidenceBuilder.build(
            company_name=company_name,
            search_data=company,
            website_data=merged_website_data,
        )

        supplier = self.verification_chain.invoke(evidence)

        

        trust_score = self.trust_engine.calculate_score(supplier)

        if trust_score >= 80:
            status = "High"
        elif trust_score >= 50:
            status = "Medium"
        else:
            status = "Low"

        strengths = []

        if supplier.website:
            strengths.append("Official website available")

        if supplier.email:
            strengths.append("Business email available")

        if supplier.phone:
            strengths.append("Business phone available")

        if supplier.certifications:
            strengths.append("Certifications found")

        if supplier.social_links:
            strengths.append("Active social presence")

        missing_information = []

        if not supplier.address:
            missing_information.append("Business address")

        if not supplier.phone:
            missing_information.append("Phone number")

        if not supplier.email:
            missing_information.append("Business email")

        if not supplier.certifications:
            missing_information.append("Certifications")

        report = VerificationReport(
            company_name=supplier.company_name,
            summary=supplier.summary,
            website=supplier.website,
            trust_score=trust_score,
            verification_status=status,
            address=supplier.address,
            phone=supplier.phone,
            email=supplier.email,
            products=supplier.products,
            services=supplier.services,

            # Add these 3 lines
            business_type=supplier.business_type,
            production_capacity=supplier.production_capacity,
            factory_locations=supplier.factory_locations,

            certifications=supplier.certifications,
            industries_served=supplier.industries_served,
            clients=supplier.clients,
            social_links=supplier.social_links,
            strengths=strengths,
            missing_information=missing_information,
        )

        return {
            "company": company,
            "report": report,
        }