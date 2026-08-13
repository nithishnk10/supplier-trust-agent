"""
Shared company-entity matching logic.

Previously, "does this search result belong to the target company?" was
answered ad hoc: once in SupplierAgent (title word-overlap + domain check
used only to decide which sources to scrape), and not at all in
ReputationService (which scanned a single blob of concatenated snippet
text for keywords, with no check that any of it referred to the target
company). That's how "Tata Steel" pulled in tatasteelchess.com, and how a
"scam" keyword in an unrelated article about a different company could
surface as a reputation flag for the company being verified.

This module gives both call sites one confidence scale:

    HIGH    - domain's first label is the company name (optionally with
              an allowed suffix like "india"), OR the full company name
              appears verbatim in the title/snippet.
    MEDIUM  - enough distinct company words appear in the title/snippet
              to clear the same threshold SupplierAgent already used for
              source filtering.
    LOW     - at least one company word appears, but below that
              threshold.
    UNKNOWN - no company word appears at all.

STOPWORDS mirrors the ignore-list SupplierAgent used when splitting the
company name into words (generic corporate suffixes like "Private
Limited" shouldn't count toward a match).
"""

import re

STOPWORDS = {
    "and", "the", "company", "private", "limited", "ltd", "works",
    "industries", "enterprise", "enterprises", "traders",
}

# Suffixes allowed to appear after the company name in a domain's first
# label and still count as the same entity (tatasteel + "in" =
# tatasteelindia.com). Anything else (nederland, uk, chess, recruit,
# jobs, ...) is a different site/entity.
ALLOWED_DOMAIN_SUFFIXES = {
    "", "in", "india", "global", "group", "ltd", "limited",
    "co", "corp", "inc", "international", "official",
}

CONFIDENCE_RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNKNOWN": 0}


def company_words(company_name: str):
    return [
        w.lower() for w in company_name.split()
        if len(w) > 2 and w.lower() not in STOPWORDS
    ]


def required_matches(words):
    return min(2, max(1, len(words)))


def is_same_entity_domain(concat_company: str, domain: str) -> bool:
    if not concat_company:
        return False

    label = domain.split(".")[0]
    label_clean = re.sub(r"[^a-z0-9]", "", label.lower())

    if label_clean == concat_company:
        return True

    if label_clean.startswith(concat_company):
        remainder = label_clean[len(concat_company):]
        return remainder in ALLOWED_DOMAIN_SUFFIXES

    return False


def match_confidence(company_name: str, text: str = "", domain: str = "") -> dict:
    """
    Returns {"level": "HIGH"|"MEDIUM"|"LOW"|"UNKNOWN", "matched_words": [...],
    "reason": "..."} describing how strongly `text`/`domain` appears to
    refer to `company_name`.
    """

    words = company_words(company_name)
    concat_company = "".join(words)
    text_lower = (text or "").lower()
    domain_lower = (domain or "").lower()
    if domain_lower.startswith("www."):
        domain_lower = domain_lower[4:]

    if domain_lower and is_same_entity_domain(concat_company, domain_lower):
        return {
            "level": "HIGH",
            "matched_words": words,
            "reason": f"domain '{domain_lower}' matches company name",
        }

    if concat_company and re.sub(r"[^a-z0-9]", "", company_name.lower()) and \
            company_name.lower() in text_lower:
        return {
            "level": "HIGH",
            "matched_words": words,
            "reason": "full company name found verbatim in text",
        }

    matched = [w for w in words if w in text_lower]
    threshold = required_matches(words)

    if len(matched) >= threshold and len(matched) > 0:
        return {
            "level": "MEDIUM",
            "matched_words": matched,
            "reason": f"{len(matched)}/{len(words)} company name words found in text",
        }

    if matched:
        return {
            "level": "LOW",
            "matched_words": matched,
            "reason": f"only {len(matched)}/{len(words)} company name words found in text",
        }

    return {
        "level": "UNKNOWN",
        "matched_words": [],
        "reason": "no company name words found in text",
    }
