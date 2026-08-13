from services.apify_service import ApifyService
from services.entity_match import match_confidence

# Keyword -> base severity of the allegation, IF it is ever verified as
# relevant to the target company. Severity describes how serious the
# allegation is, not whether it's actually true or actually about this
# company - that's what entity_match + source credibility are for.
NEGATIVE_KEYWORDS = {
    "scam": "HIGH",
    "fraud": "HIGH",
    "fraudulent": "HIGH",
    "lawsuit": "HIGH",
    "sued": "HIGH",
    "bankruptcy": "HIGH",
    "insolvent": "HIGH",
    "sanctioned": "HIGH",
    "sanctions": "HIGH",
    "blacklisted": "HIGH",
    "banned": "MEDIUM",
    "cheated": "HIGH",
    "cheating": "HIGH",
    "fake company": "HIGH",
    "not genuine": "MEDIUM",
    "complaint": "LOW",
    "complaints": "LOW",
}

# Domains whose reporting on an allegation should be trusted more than a
# random blog. This is intentionally conservative - anything not listed
# here defaults to LOW credibility, which caps how confident a signal can
# ever become (see _source_credibility / _evidence_confidence).
HIGH_CREDIBILITY_DOMAINS = [
    ".gov.in", ".gov", "rbi.org.in", "sebi.gov.in", "mca.gov.in",
    "ecourts.gov.in", "nclt.gov.in", "un.org", "ofac.treasury.gov",
    "reuters.com", "bloomberg.com", "livemint.com", "economictimes.indiatimes.com",
    "business-standard.com", "thehindu.com", "hindustantimes.com",
    "timesofindia.indiatimes.com", "indianexpress.com",
]

MEDIUM_CREDIBILITY_DOMAINS = [
    "zaubacorp.com", "tofler.in", "crunchbase.com", "moneycontrol.com",
    "screener.in", "glassdoor.com", "indiamart.com", "tradeindia.com",
]

# Generic scam-prevention / how-to-spot-a-scam content isn't reporting on
# any specific company - it's an article that happens to contain the
# word "scam". This is what TEST 2 in the audit ("scam" keyword found in
# a generic scam-prevention article) is guarding against.
GENERIC_ARTICLE_MARKERS = [
    "how to spot", "how to avoid", "warning signs", "red flags to watch",
    "tips to avoid", "protect yourself from", "common scams",
]


class ReputationService:

    def __init__(self):
        self.apify = ApifyService()

    def get_reputation(self, company_name: str):
        """
        Returns:
        {
            "signals": [ {...structured signal...}, ... ],
            "verified_negative": [ signal, ... ],   # subset, for scoring
            "potential_negative": [ signal, ... ],  # subset, for display only
            "state": "NO_NEGATIVE_EVIDENCE" | "POTENTIAL_NEGATIVE_MENTION"
                     | "VERIFIED_NEGATIVE_SIGNAL",
            "flags": [...],  # back-compat: plain keyword strings, verified only
        }
        """

        results = self.apify.search_reputation(company_name)

        signals = []

        for item in results or []:
            title = item.get("title", "") or ""
            snippet = item.get("snippet", "") or ""
            link = item.get("link", "") or ""
            combined = f"{title} {snippet}"
            combined_lower = combined.lower()

            hit_keywords = [kw for kw in NEGATIVE_KEYWORDS if kw in combined_lower]

            if not hit_keywords:
                continue

            if any(marker in combined_lower for marker in GENERIC_ARTICLE_MARKERS):
                # Generic "how to avoid scams" content - not an allegation
                # against any company, so it never becomes a signal at all.
                continue

            domain = self._extract_domain(link)
            match = match_confidence(company_name, text=combined, domain=domain)

            if match["level"] in ("UNKNOWN", "LOW"):
                # Too weak to attribute to THIS company - drop rather than
                # show a low-confidence accusation (TEST 3: similarly
                # named but different company should produce no signal).
                continue

            credibility = self._source_credibility(domain)
            severity = self._max_severity(hit_keywords)
            confidence = self._evidence_confidence(match["level"], credibility)

            # A signal is "verified" only when the entity match is strong,
            # the source is at least moderately credible, and the
            # resulting confidence clears a bar. Anything else is a
            # potential mention: shown for human review, never treated as
            # a confirmed negative.
            verified = (
                match["level"] == "HIGH"
                and credibility in ("HIGH", "MEDIUM")
                and confidence >= 0.6
            )

            signals.append({
                "type": "reputation",
                "company": company_name,
                "title": title,
                "snippet": snippet,
                "url": link,
                "source": domain or "unknown",
                "matched_keywords": hit_keywords,
                "entity_match_confidence": match["level"],
                "entity_match_reason": match["reason"],
                "evidence_confidence": confidence,
                "source_credibility": credibility,
                "severity": severity,
                "verified": verified,
            })

        verified_negative = [s for s in signals if s["verified"]]
        potential_negative = [s for s in signals if not s["verified"]]

        if verified_negative:
            state = "VERIFIED_NEGATIVE_SIGNAL"
        elif potential_negative:
            state = "POTENTIAL_NEGATIVE_MENTION"
        else:
            state = "NO_NEGATIVE_EVIDENCE"

        return {
            "signals": signals,
            "verified_negative": verified_negative,
            "potential_negative": potential_negative,
            "state": state,
            # Back-compat for any caller still reading plain flags -
            # only ever populated from VERIFIED signals now, never from
            # an unverified keyword hit.
            "flags": sorted({kw for s in verified_negative for kw in s["matched_keywords"]}),
        }

    @staticmethod
    def _extract_domain(url: str) -> str:
        if not url:
            return ""
        domain = url.split("//")[-1].split("/")[0].lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain

    @staticmethod
    def _source_credibility(domain: str) -> str:
        if not domain:
            return "LOW"
        if any(d in domain for d in HIGH_CREDIBILITY_DOMAINS):
            return "HIGH"
        if any(d in domain for d in MEDIUM_CREDIBILITY_DOMAINS):
            return "MEDIUM"
        return "LOW"

    @staticmethod
    def _max_severity(hit_keywords) -> str:
        severities = [NEGATIVE_KEYWORDS[kw] for kw in hit_keywords]
        if "HIGH" in severities:
            return "HIGH"
        if "MEDIUM" in severities:
            return "MEDIUM"
        return "LOW"

    @staticmethod
    def _evidence_confidence(entity_level: str, credibility: str) -> float:
        entity_weight = {"HIGH": 1.0, "MEDIUM": 0.6, "LOW": 0.3, "UNKNOWN": 0.0}[entity_level]
        credibility_weight = {"HIGH": 1.0, "MEDIUM": 0.75, "LOW": 0.45}[credibility]
        return round(entity_weight * credibility_weight, 2)
