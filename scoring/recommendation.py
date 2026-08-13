"""
Deterministic final recommendation.

The audit's requirement #10 is explicit: "The final recommendation must
be based primarily on the structured verification/scoring result. The
LLM should explain the recommendation, not arbitrarily determine the
score." So this is plain Python over the score breakdown + reputation
result - no LLM call, nothing that could invent a risk that isn't in the
evidence.

A verified HIGH-severity reputation signal overrides the score threshold
and forces NOT_RECOMMENDED / HIGH_RISK regardless of how well the other
categories scored - a confirmed fraud/sanctions finding shouldn't be
outvoted by a good products list.
"""

STATES = [
    "STRONGLY_RECOMMENDED",
    "RECOMMENDED",
    "CONDITIONAL_APPROVAL",
    "HIGH_RISK",
    "NOT_RECOMMENDED",
]


def recommend(breakdown: dict, reputation_result: dict) -> dict:
    verified_negative = reputation_result.get("verified_negative", [])
    has_high_severity_verified = any(s["severity"] == "HIGH" for s in verified_negative)
    has_verified_negative = bool(verified_negative)

    score = breakdown["total_score"]
    reasons = []
    actions = []

    def cat(name):
        return breakdown[name]

    # ---- Reputation overrides first --------------------------------
    if has_high_severity_verified:
        state = "NOT_RECOMMENDED"
        reasons.append("Verified high-severity negative reputation evidence found from a credible, "
                        "company-specific source.")
        for s in verified_negative:
            if s["severity"] == "HIGH":
                reasons.append(f"- {s['source']}: {', '.join(s['matched_keywords'])} ({s['url']})")
        actions.append("Escalate for manual compliance/legal review before any engagement.")
        return _build(state, score, breakdown, reasons, actions)

    if has_verified_negative:
        # Verified but only MEDIUM/LOW severity - serious enough to cap
        # the recommendation, but not an automatic hard stop.
        state = "HIGH_RISK" if score < 65 else "CONDITIONAL_APPROVAL"
        reasons.append("Verified negative reputation evidence found (moderate/low severity, credible source).")
        actions.append("Request a written explanation from the supplier and independently confirm resolution "
                        "before proceeding.")
    else:
        state = None  # fall through to score-based logic below

    # ---- Score-based logic ------------------------------------------
    if state is None:
        if score >= 80:
            state = "STRONGLY_RECOMMENDED"
        elif score >= 65:
            state = "RECOMMENDED"
        elif score >= 45:
            state = "CONDITIONAL_APPROVAL"
        else:
            state = "HIGH_RISK" if score >= 25 else "NOT_RECOMMENDED"

    # ---- Explain each category briefly -------------------------------
    for name in ("identity", "capability", "compliance", "business", "digital_presence"):
        c = cat(name)
        if c["status"] == "verified":
            reasons.append(f"{name.replace('_', ' ').title()} verified ({c['score']}/{c['max_score']})")
        elif c["status"] == "not_verified":
            reasons.append(f"{name.replace('_', ' ').title()} could not be verified ({c['score']}/{c['max_score']})")

    rep = cat("reputation")
    if rep["status"] == "no_negative_evidence":
        reasons.append("No negative reputation evidence found.")

    # ---- Required actions for gaps ------------------------------------
    if cat("compliance")["score"] == 0:
        actions.append("Request current certifications/registrations (ISO, GST, MSME, or industry-specific).")
    if cat("capability")["reasons"] and "Production capacity not disclosed" in cat("capability")["reasons"]:
        actions.append("Request a recent production-capacity or factory-capacity document.")
    if cat("identity")["status"] != "verified":
        actions.append("Independently confirm business address, phone, and email directly with the supplier.")

    return _build(state, score, breakdown, reasons, actions)


def _build(state, score, breakdown, reasons, actions):
    return {
        "recommendation": state,
        "trust_score": score,
        "reasons": reasons,
        "required_actions": actions,
    }
