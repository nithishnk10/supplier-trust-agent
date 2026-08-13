from models.supplier_profile import SupplierProfile


class TrustEngine:
    """
    Deterministic, explainable scoring.

    Every category exposes score / max_score / status / reasons so the UI
    (and this class's own unit tests) can show exactly why a total came
    out the way it did - this replaces the old calculate_score(), which
    returned a single int with no way to see which category dragged it
    down (the "everything says Verified but the score is 30/100" bug).

        Identity ........................ 20
        Capability ...................... 25
        Compliance ...................... 20
        Business background ............. 10
        Digital presence ................. 5
        Reputation ....................... 20 (never penalized for an
                                                 absence of evidence -
                                                 only for a VERIFIED
                                                 negative signal)
        --------------------------------------
        Total ........................... 100

    calculate_score() is kept for backward compatibility and simply
    returns breakdown["total_score"].
    """

    CATEGORY_MAX = {
        "identity": 20,
        "capability": 25,
        "compliance": 20,
        "business": 10,
        "digital_presence": 5,
        "reputation": 20,
    }

    def calculate_score(self, supplier: SupplierProfile, reputation_result: dict = None) -> int:
        return self.calculate_breakdown(supplier, reputation_result)["total_score"]

    def calculate_breakdown(self, supplier: SupplierProfile, reputation_result: dict = None) -> dict:

        reputation_result = reputation_result or {"state": "NO_NEGATIVE_EVIDENCE", "verified_negative": [], "potential_negative": []}

        identity = self._score_identity(supplier)
        capability = self._score_capability(supplier)
        compliance = self._score_compliance(supplier)
        business = self._score_business(supplier)
        digital_presence = self._score_digital_presence(supplier)
        reputation = self._score_reputation(reputation_result)

        categories = {
            "identity": identity,
            "capability": capability,
            "compliance": compliance,
            "business": business,
            "digital_presence": digital_presence,
            "reputation": reputation,
        }

        total_score = sum(c["score"] for c in categories.values())
        total_score = max(0, min(total_score, 100))

        return {
            **categories,
            "total_score": total_score,
            "max_score": 100,
        }

    # ------------------------------------------------------------------
    # Identity - max 20. A website URL merely existing is not the same
    # as it being real (see SupplierAgent._select_official_website /
    # website_verified), so an unscraped/unverified URL earns far less.
    # ------------------------------------------------------------------
    def _score_identity(self, supplier: SupplierProfile) -> dict:
        score = 0
        reasons = []

        if supplier.website and supplier.website_verified:
            score += 10
            reasons.append("Official website identified and independently verified (scraped successfully)")
        elif supplier.website:
            score += 3
            reasons.append("Website reference found but could not be independently verified (scrape failed or unattempted)")
        else:
            reasons.append("No official website identified")

        if supplier.email:
            score += 4
            reasons.append("Business email found")
        else:
            reasons.append("No business email found")

        if supplier.phone:
            score += 4
            reasons.append("Business phone found")
        else:
            reasons.append("No business phone found")

        if supplier.address:
            score += 2
            reasons.append("Business address found")
        else:
            reasons.append("No business address found")

        status = self._status(score, 20, verified_if_full=True)

        return {"score": score, "max_score": 20, "status": status, "reasons": reasons}

    # ------------------------------------------------------------------
    # Capability - max 25.
    # ------------------------------------------------------------------
    def _score_capability(self, supplier: SupplierProfile) -> dict:
        score = 0
        reasons = []

        if supplier.products:
            score += 9
            reasons.append(f"{len(supplier.products)} product(s) identified")
        else:
            reasons.append("No products identified")

        if supplier.services:
            score += 6
            reasons.append(f"{len(supplier.services)} service(s) identified")
        else:
            reasons.append("No services identified")

        if supplier.production_capacity:
            score += 5
            reasons.append("Production capacity disclosed")
        else:
            reasons.append("Production capacity not disclosed")

        if supplier.factory_locations:
            score += 3
            reasons.append("Factory/manufacturing location(s) disclosed")
        else:
            reasons.append("No factory/manufacturing locations disclosed")

        if supplier.manufacturing:
            score += 1
        if supplier.exports:
            score += 1

        status = self._status(score, 25, verified_if_full=False, partial_at=(9, 6))

        return {"score": score, "max_score": 25, "status": status, "reasons": reasons}

    # ------------------------------------------------------------------
    # Compliance - max 20.
    # ------------------------------------------------------------------
    def _score_compliance(self, supplier: SupplierProfile) -> dict:
        score = 0
        reasons = []

        if supplier.certifications:
            score = min(len(supplier.certifications) * 5, 20)
            reasons.append(f"{len(supplier.certifications)} certification(s)/registration(s) found: "
                            f"{', '.join(supplier.certifications[:5])}")
        else:
            reasons.append("No certifications or compliance registrations found")

        status = "verified" if score >= 15 else "partially_verified" if score > 0 else "not_verified"

        return {"score": score, "max_score": 20, "status": status, "reasons": reasons}

    # ------------------------------------------------------------------
    # Business background - max 10.
    # ------------------------------------------------------------------
    def _score_business(self, supplier: SupplierProfile) -> dict:
        score = 0
        reasons = []

        if supplier.summary:
            score += 5
            reasons.append("Business overview available")
        else:
            reasons.append("No business overview available")

        if supplier.business_type:
            score += 2
            reasons.append(f"Business type identified: {supplier.business_type}")
        else:
            reasons.append("Business type not identified")

        if supplier.years_in_business:
            if supplier.years_in_business >= 10:
                score += 3
            elif supplier.years_in_business >= 5:
                score += 2
            else:
                score += 1
            reasons.append(f"{supplier.years_in_business} years in business")
        else:
            reasons.append("Years in business not disclosed")

        status = "verified" if score >= 8 else "partially_verified" if score > 0 else "not_verified"

        return {"score": score, "max_score": 10, "status": status, "reasons": reasons}

    # ------------------------------------------------------------------
    # Digital presence - max 5.
    # ------------------------------------------------------------------
    def _score_digital_presence(self, supplier: SupplierProfile) -> dict:
        score = 0
        reasons = []

        if supplier.social_links:
            score += 5
            reasons.append(f"{len(supplier.social_links)} social/business profile link(s) found")
        else:
            reasons.append("No social/business profile links found")

        status = "verified" if score == 5 else "not_verified"

        return {"score": score, "max_score": 5, "status": status, "reasons": reasons}

    # ------------------------------------------------------------------
    # Reputation - max 20. This is the category the audit specifically
    # flagged: missing/absent reputation information must NEVER be
    # penalized, and a penalty must NEVER be applied just because a
    # negative keyword appeared somewhere in a search snippet - only a
    # VERIFIED signal (see ReputationService) can reduce this score, and
    # the size of the reduction depends on that signal's severity and
    # confidence, not on the raw keyword.
    # ------------------------------------------------------------------
    def _score_reputation(self, reputation_result: dict) -> dict:
        state = reputation_result.get("state", "NO_NEGATIVE_EVIDENCE")
        verified = reputation_result.get("verified_negative", [])
        potential = reputation_result.get("potential_negative", [])

        if state == "NO_NEGATIVE_EVIDENCE":
            return {
                "score": 18,
                "max_score": 20,
                "status": "no_negative_evidence",
                "reasons": ["No negative reputation evidence found in the public sources searched. "
                            "No score penalty applied."],
            }

        if state == "POTENTIAL_NEGATIVE_MENTION":
            # Unverified mentions are surfaced for human review but are
            # deliberately given only a small, capped deduction - a
            # low-confidence entity match or low-credibility source must
            # not produce a strong penalty (see audit item 14).
            reasons = [
                f"Unverified mention (not scored as a confirmed negative): "
                f"'{s['matched_keywords'][0]}' in {s['source']} "
                f"(entity match: {s['entity_match_confidence']}, source credibility: {s['source_credibility']})"
                for s in potential[:3]
            ]
            reasons.append("Score reduced only slightly - these mentions have not been verified as relevant, "
                            "credible, and specific to this company.")
            return {
                "score": 14,
                "max_score": 20,
                "status": "potential_negative_mention",
                "reasons": reasons,
            }

        # VERIFIED_NEGATIVE_SIGNAL
        worst = max(verified, key=lambda s: {"HIGH": 3, "MEDIUM": 2, "LOW": 1}[s["severity"]])
        severity = worst["severity"]
        confidence = worst["evidence_confidence"]

        if severity == "HIGH" and confidence >= 0.85:
            score = 0
        elif severity == "HIGH":
            score = 3
        elif severity == "MEDIUM":
            score = 8
        else:
            score = 12

        reasons = [
            f"Verified negative signal: '{', '.join(s['matched_keywords'])}' reported by {s['source']} "
            f"(severity: {s['severity']}, confidence: {s['evidence_confidence']}) - {s['url']}"
            for s in verified[:3]
        ]

        return {
            "score": score,
            "max_score": 20,
            "status": "verified_negative_signal",
            "reasons": reasons,
        }

    @staticmethod
    def _status(score, max_score, verified_if_full=True, partial_at=None):
        if partial_at:
            hi, lo = partial_at
            if score >= hi:
                return "verified"
            if score >= lo:
                return "partially_verified"
            return "not_verified"

        if score == max_score:
            return "verified"
        if score > 0:
            return "partially_verified"
        return "not_verified"
