from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

from services.apify_service import ApifyService
from services.web_scraper import WebScraper
from services.evidence_builder import EvidenceBuilder
from services.reputation_service import ReputationService
from services.assessment_service import AssessmentService
from services.entity_match import company_words as get_company_words, \
    required_matches as get_required_matches, is_same_entity_domain, match_confidence
from chains.verification_chain import VerificationChain
from scoring.trust_engine import TrustEngine
from scoring.recommendation import recommend

from models.verification_report import VerificationReport


SOURCE_TYPE_PRIORITY = {
    "official": 0,
    "registry": 1,
    "marketplace": 2,
    "review": 3,
    "social": 4,
}

STATUS_LABEL = {
    "verified": "Verified",
    "partially_verified": "Partially Verified",
    "not_verified": "Not Verified",
}

ADDITIONAL_VERIFICATION_INFO = {
    "address": {
        "field": "Business address",
        "why_it_matters": "Confirms the supplier operates from a real, physical location.",
        "request": "Request a recent utility bill, lease agreement, or registration document showing the address.",
    },
    "phone": {
        "field": "Phone number",
        "why_it_matters": "A working business line is a basic contactability check before onboarding.",
        "request": "Request a direct business phone number and confirm it is answered by the company.",
    },
    "email": {
        "field": "Business email",
        "why_it_matters": "A company-domain email is a basic contactability and identity check.",
        "request": "Request a company-domain email address (avoid personal/free-email-only contacts).",
    },
    "certifications": {
        "field": "Certifications",
        "why_it_matters": "Certifications (ISO, GST, MSME, industry-specific) support compliance due diligence.",
        "request": "Request current certification or registration documents.",
    },
    "production_capacity": {
        "field": "Production capacity",
        "why_it_matters": "Confirms the supplier can plausibly meet the volumes required.",
        "request": "Request a recent production-capacity or factory-capacity document.",
    },
}


class SupplierAgent:

    def __init__(self):
        self.search_service = ApifyService()
        self.scraper = WebScraper()
        self.reputation_service = ReputationService()
        self.verification_chain = VerificationChain()
        self.trust_engine = TrustEngine()
        self.assessment_service = AssessmentService()

    def verify(self, company_name: str):

        company_word_list = get_company_words(company_name)
        required_matches = get_required_matches(company_word_list)
        concat_company = "".join(company_word_list)

        # The company search and the reputation search are completely
        # independent Apify calls - running them concurrently was one of
        # the biggest wins for wall-clock time (reputation alone was
        # regularly adding 1-2+ minutes running sequentially).
        with ThreadPoolExecutor(max_workers=2) as executor:
            company_future = executor.submit(self.search_service.search_company, company_name)
            reputation_future = executor.submit(self.reputation_service.get_reputation, company_name)

            company = company_future.result()

            if not company:
                raise ValueError(f"No company found for '{company_name}'.")

            reputation_result = reputation_future.result()

        skip_domains = [
            "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "youtube.com",
            "hindustantimes.com", "timesofindia.com", "thehindu.com", "indianexpress.com",
            "economictimes.com", "business-standard.com",
            "screener.in", "moneycontrol.com",
            "glassdoor.com", "indeed.com", "naukri.com",
            "play.google.com",
            ".gov.in",
            "wikipedia.org",
        ]

        processed_domains = set()
        candidate_sources = []

        for source in company["sources"]:

            domain = urlparse(source["website"]).netloc.lower()
            if domain.startswith("www."):
                domain = domain[4:]

            title = source["title"].lower()

            title_matches = sum(word in title for word in company_word_list)
            domain_is_same_entity = is_same_entity_domain(concat_company, domain)

            # A source is relevant if EITHER its title clearly references
            # the company by name, OR its domain's first label is the
            # company name (optionally + an allowed suffix like "india").
            if title_matches < required_matches and not domain_is_same_entity:
                continue

            if domain in processed_domains:
                continue
            processed_domains.add(domain)

            if any(skip_domain in source["website"].lower() for skip_domain in skip_domains):
                continue
            if source["website"].lower().endswith(".pdf"):
                continue

            url = source["website"].lower()
            if any(keyword in url for keyword in [
                "career", "careers", "jobs", "job-application", "current-openings",
            ]):
                continue

            candidate_sources.append(source)

        website_sources = self._scrape_sources_concurrently(candidate_sources)

        website_sources.sort(key=lambda s: SOURCE_TYPE_PRIORITY.get(s["type"], 99))

        merged_website_data = {
            "title": "", "text": "", "emails": [], "phones": [],
            "social_links": [], "contact_page": None, "address_candidates": [],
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
            merged_website_data["address_candidates"].extend(data.get("address_candidates", []))

            if not merged_website_data["contact_page"]:
                merged_website_data["contact_page"] = data.get("contact_page")

        merged_website_data["emails"] = list(set(merged_website_data["emails"]))
        merged_website_data["phones"] = list(set(merged_website_data["phones"]))
        merged_website_data["social_links"] = list(set(merged_website_data["social_links"]))
        merged_website_data["address_candidates"] = list(dict.fromkeys(
            merged_website_data["address_candidates"]
        ))[:5]

        # Select the official website from EVIDENCE rather than assuming
        # organic_results[0] - see _select_official_website. This directly
        # addresses audit item 5 ("do not assume first Google result is
        # the official site").
        official_website, official_confidence, website_verified = self._select_official_website(
            company_name, company, website_sources
        )

        evidence = EvidenceBuilder.build(
            company_name=company_name,
            search_data=company,
            website_data=merged_website_data,
        )

        supplier = self.verification_chain.invoke(evidence)

        # Agent-level facts override anything the extraction LLM guessed
        # for these two fields - they are evidence-selected, not inferred.
        supplier.website = official_website
        supplier.website_verified = website_verified
        supplier.reputation_flags = reputation_result.get("flags", [])

        breakdown = self.trust_engine.calculate_breakdown(supplier, reputation_result)
        trust_score = breakdown["total_score"]

        if trust_score >= 80:
            status = "High"
        elif trust_score >= 50:
            status = "Medium"
        else:
            status = "Low"

        strengths = []
        if supplier.website and website_verified:
            strengths.append("Official website identified and independently verified")
        elif supplier.website:
            strengths.append("Website reference found (not independently verified)")
        if supplier.email:
            strengths.append("Business email available")
        if supplier.phone:
            strengths.append("Business phone available")
        if supplier.certifications:
            strengths.append("Certifications found")
        if supplier.social_links:
            strengths.append("Active social presence")
        if supplier.production_capacity:
            strengths.append("Production capacity disclosed")
        if reputation_result["state"] == "NO_NEGATIVE_EVIDENCE":
            strengths.append("No negative reputation evidence found in public sources")

        missing_information = []
        additional_verification = []
        for key in ("address", "phone", "email", "certifications", "production_capacity"):
            if not getattr(supplier, key):
                info = ADDITIONAL_VERIFICATION_INFO[key]
                missing_information.append(info["field"])
                additional_verification.append(info)

        rec = recommend(breakdown, reputation_result)

        ai_assessment = self.assessment_service.generate(supplier, breakdown, reputation_result, rec)

        report = VerificationReport(
            company_name=supplier.company_name,
            summary=supplier.summary,
            website=supplier.website,
            official_website_confidence=official_confidence,
            trust_score=trust_score,
            verification_status=status,

            identity_verification=STATUS_LABEL[breakdown["identity"]["status"]],
            capability_verification=STATUS_LABEL[breakdown["capability"]["status"]],
            compliance_verification=STATUS_LABEL[breakdown["compliance"]["status"]],
            business_verification=STATUS_LABEL[breakdown["business"]["status"]],
            digital_presence_verification=STATUS_LABEL[breakdown["digital_presence"]["status"]],

            address=supplier.address,
            phone=supplier.phone,
            email=supplier.email,
            products=supplier.products,
            services=supplier.services,

            business_type=supplier.business_type,
            production_capacity=supplier.production_capacity,
            factory_locations=supplier.factory_locations,

            certifications=supplier.certifications,
            industries_served=supplier.industries_served,
            clients=supplier.clients,
            social_links=supplier.social_links,
            strengths=strengths,
            missing_information=missing_information,
            additional_verification=additional_verification,

            reputation_flags=supplier.reputation_flags,
            reputation_signals=reputation_result["signals"],
            reputation_state=reputation_result["state"],

            score_breakdown=breakdown,

            recommendation=rec["recommendation"],
            recommendation_reasons=rec["reasons"],
            required_actions=rec["required_actions"],

            ai_assessment=ai_assessment,
        )

        return {
            "company": company,
            "report": report,
        }

    def _select_official_website(self, company_name: str, company: dict, website_sources: list):
        """
        Picks the official website from evidence instead of assuming
        organic_results[0]. Ranking, best first:

            1. type == "official", domain/title match HIGH, scraped OK
            2. type == "official", domain/title match HIGH, scrape failed
            3. type == "official", domain/title match MEDIUM, scraped OK
            4. type == "official", domain/title match MEDIUM, scrape failed

        Returns (website_url, confidence, verified):
            confidence: HIGH | MEDIUM | LOW | UNKNOWN
            verified:   True only if the selected candidate actually
                        scraped successfully AND matched with at least
                        MEDIUM confidence.
        """
        rank_order = {("HIGH", True): 0, ("HIGH", False): 1, ("MEDIUM", True): 2, ("MEDIUM", False): 3}

        candidates = []
        for src in website_sources:
            if src["type"] != "official":
                continue

            domain = urlparse(src["url"]).netloc.lower()
            if domain.startswith("www."):
                domain = domain[4:]

            text = f"{src.get('source', '')} {src['data'].get('title', '')}"
            match = match_confidence(company_name, text=text, domain=domain)

            if match["level"] not in ("HIGH", "MEDIUM"):
                continue

            scraped_ok = not src["data"].get("error")
            candidates.append((src, match["level"], scraped_ok))

        candidates.sort(key=lambda c: rank_order.get((c[1], c[2]), 9))

        if candidates:
            best_src, level, scraped_ok = candidates[0]
            confidence = level if scraped_ok else ("MEDIUM" if level == "HIGH" else "LOW")
            verified = scraped_ok
            return best_src["url"], confidence, verified

        # No candidate could be confidently identified as the official
        # site from scraped evidence. Falling back to the raw search
        # result keeps the URL visible to the user, but it is explicitly
        # marked LOW confidence / unverified rather than presented as
        # verified - status = NOT_VERIFIED per audit item 5.
        fallback_url = company.get("website")
        return fallback_url, ("LOW" if fallback_url else "UNKNOWN"), False

    def _scrape_sources_concurrently(self, candidate_sources, max_workers: int = 4):
        website_sources = []

        if not candidate_sources:
            return website_sources

        def scrape_one(source):
            data = self.scraper.scrape(source["website"])
            return source, data

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(scrape_one, source) for source in candidate_sources]

            for future in as_completed(futures):
                try:
                    source, data = future.result()
                except Exception as e:
                    print(f"Scrape task raised an unexpected error: {e}")
                    continue

                url = source["website"].lower()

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

                # NOTE: unlike the previous version, a failed scrape is no
                # longer silently dropped here - it's kept (with its
                # "error": "SCRAPE_FAILED" data) so _select_official_website
                # can still identify *which URL* is the official site even
                # when the scrape itself failed, and mark it unverified
                # rather than losing the URL entirely (audit item 6: a
                # scrape timeout must not silently erase the candidate).
                website_sources.append({
                    "source": source["title"],
                    "url": source["website"],
                    "type": source_type,
                    "data": data
                })

        return website_sources