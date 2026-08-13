from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class VerificationReport(BaseModel):

    company_name: str = Field(description="Supplier company name")

    summary: str = Field(description="Brief supplier overview")

    website: Optional[str] = None

    # Set only when a source was actually selected as the official site
    # using the signals in SupplierAgent._select_official_website (domain
    # match, successful scrape, contact info found) - NOT just "first
    # Google result". See official_website_confidence for why.
    official_website_confidence: str = "UNKNOWN"  # HIGH | MEDIUM | LOW | UNKNOWN

    trust_score: int = Field(
        ge=0,
        le=100,
        description="Overall trust score"
    )

    verification_status: str = Field(
        description="High, Medium, or Low confidence supplier"
    )

    identity_verification: str = "Not Verified"
    capability_verification: str = "Not Verified"
    compliance_verification: str = "Not Verified"
    business_verification: str = "Not Verified"
    digital_presence_verification: str = "Not Verified"

    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

    products: List[str] = Field(default_factory=list)
    services: List[str] = Field(default_factory=list)

    business_type: Optional[str] = None
    production_capacity: Optional[str] = None
    factory_locations: List[str] = Field(default_factory=list)

    certifications: List[str] = Field(default_factory=list)

    industries_served: List[str] = Field(default_factory=list)

    clients: List[str] = Field(default_factory=list)

    social_links: List[str] = Field(default_factory=list)

    strengths: List[str] = Field(default_factory=list)

    # Back-compat: plain field-name list. New callers should prefer
    # additional_verification below, which explains *why* each item
    # matters and what to request instead of just naming the field.
    missing_information: List[str] = Field(default_factory=list)

    additional_verification: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Each item: {field, why_it_matters, request}",
    )

    # Back-compat: plain verified-keyword list (see ReputationService.flags).
    reputation_flags: List[str] = Field(default_factory=list)

    # NEW: full structured reputation signals for the UI - each one an
    # entity-matched, credibility-weighted, verified/unverified finding.
    # See services/reputation_service.py for the shape of each dict.
    reputation_signals: List[Dict[str, Any]] = Field(default_factory=list)
    reputation_state: str = "NO_NEGATIVE_EVIDENCE"

    # NEW: explainable, mathematically-consistent score breakdown - see
    # scoring/trust_engine.py. total_score always equals trust_score.
    score_breakdown: Dict[str, Any] = Field(default_factory=dict)

    # NEW: deterministic recommendation (computed by scoring/recommendation.py
    # from score_breakdown + verified reputation signals, not by the LLM)
    # plus the reasons and any required follow-up actions behind it.
    recommendation: str = "NOT_RECOMMENDED"
    recommendation_reasons: List[str] = Field(default_factory=list)
    required_actions: List[str] = Field(default_factory=list)

    # NEW: narrative written by the AI assessment step from the
    # structured evidence above - explains the score, it doesn't set it.
    ai_assessment: Optional[str] = None
