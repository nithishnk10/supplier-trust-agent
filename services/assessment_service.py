import json

from langchain_core.prompts import PromptTemplate

from prompts.assessment_prompt import ASSESSMENT_TEMPLATE
from services.llm_service import LLMService


class AssessmentService:
    """
    Turns the already-scored, already-verified evidence into a short
    narrative. This call happens AFTER TrustEngine/recommend() have run,
    and is explicitly told not to change or restate a different score -
    see prompts/assessment_prompt.py. If the LLM call fails for any
    reason, _fallback_narrative() produces an equivalent (if blunter)
    summary purely from the structured data, so a flaky LLM call never
    breaks report generation.
    """

    def __init__(self):
        self._llm = None

    def generate(self, supplier, breakdown: dict, reputation_result: dict, recommendation: dict) -> str:

        evidence_summary = self._build_evidence_summary(supplier, breakdown, reputation_result, recommendation)
        sample_source = "N/A"
        if reputation_result.get("verified_negative"):
            sample_source = reputation_result["verified_negative"][0]["source"]

        try:
            if self._llm is None:
                self._llm = LLMService.get_llm()

            prompt = PromptTemplate(
                template=ASSESSMENT_TEMPLATE,
                input_variables=["evidence_summary", "sample_source"],
            )

            chain = prompt | self._llm

            result = chain.invoke({
                "evidence_summary": evidence_summary,
                "sample_source": sample_source,
            })

            text = getattr(result, "content", None) or str(result)
            text = text.strip()

            if text:
                return text

        except Exception as e:
            print(f"AI assessment generation failed, using fallback narrative: {e}")

        return self._fallback_narrative(supplier, breakdown, reputation_result, recommendation)

    @staticmethod
    def _build_evidence_summary(supplier, breakdown, reputation_result, recommendation) -> str:
        summary = {
            "company_name": supplier.company_name,
            "category_scores": {
                name: {"score": c["score"], "max_score": c["max_score"], "status": c["status"]}
                for name, c in breakdown.items()
                if isinstance(c, dict) and "score" in c
            },
            "total_score": breakdown["total_score"],
            "verified_facts": {
                "website_verified": supplier.website_verified,
                "email": bool(supplier.email),
                "phone": bool(supplier.phone),
                "address": bool(supplier.address),
                "certifications": supplier.certifications,
                "production_capacity_disclosed": bool(supplier.production_capacity),
            },
            "reputation_state": reputation_result.get("state"),
            "verified_negative_signals": [
                {"source": s["source"], "keywords": s["matched_keywords"], "severity": s["severity"], "url": s["url"]}
                for s in reputation_result.get("verified_negative", [])
            ],
            "recommendation": recommendation["recommendation"],
        }
        return json.dumps(summary, indent=2)

    @staticmethod
    def _fallback_narrative(supplier, breakdown, reputation_result, recommendation) -> str:
        verified_bits = []
        if supplier.website_verified:
            verified_bits.append("the official website")
        if supplier.email:
            verified_bits.append("a business email")
        if supplier.phone:
            verified_bits.append("a business phone number")
        if supplier.certifications:
            verified_bits.append(f"{len(supplier.certifications)} certification(s)")

        verified_text = (
            f"Verified: {', '.join(verified_bits)}." if verified_bits
            else "Little could be independently verified from public sources."
        )

        unresolved = [name.replace("_", " ") for name, c in breakdown.items()
                      if isinstance(c, dict) and c.get("status") in ("not_verified", "partially_verified")]
        unresolved_text = f"Not independently verified: {', '.join(unresolved)}." if unresolved else ""

        rep = reputation_result
        if rep.get("verified_negative"):
            worst = rep["verified_negative"][0]
            rep_text = (f"A verified negative reputation signal was found via {worst['source']} "
                        f"({', '.join(worst['matched_keywords'])}, severity {worst['severity']}).")
        elif rep.get("potential_negative"):
            rep_text = "One or more unverified, low-confidence mentions were found and should be reviewed manually."
        else:
            rep_text = "No negative reputation evidence was found in the public sources searched."

        return (
            f"{verified_text} {unresolved_text} {rep_text} "
            f"Based on the structured evidence, the recommendation is {recommendation['recommendation']}."
        ).strip()
