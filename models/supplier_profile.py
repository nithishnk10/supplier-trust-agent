from typing import List, Optional
from pydantic import BaseModel, Field


class SupplierProfile(BaseModel):
    """
    Structured supplier information extracted by the LLM.
    This model contains ONLY factual information.
    No scores or recommendations should be stored here.

    NOTE: `website_verified` and `reputation_flags` are NOT populated by
    the LLM. They're set by SupplierAgent after extraction, based on
    whether the site actually scraped successfully and what the
    reputation search turned up. They live here (rather than only on
    the report) so TrustEngine can use them without depending on the
    report layer.
    """

    # -------------------------
    # Basic Information
    # -------------------------
    company_name: str
    summary: str

    website: Optional[str] = None

    # -------------------------
    # Contact Information
    # -------------------------
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

    # -------------------------
    # Business Information
    # -------------------------
    years_in_business: Optional[int] = None
    industries_served: List[str] = Field(default_factory=list)

    # -------------------------
    # Products & Services
    # -------------------------
    products: List[str] = Field(default_factory=list)
    services: List[str] = Field(default_factory=list)

    manufacturing: bool = False
    exports: bool = False

    # -------------------------
    # Compliance
    # -------------------------
    certifications: List[str] = Field(default_factory=list)

    # -------------------------
    # Business Proof
    # -------------------------
    clients: List[str] = Field(default_factory=list)

    # -------------------------
    # Digital Presence
    # -------------------------
    social_links: List[str] = Field(default_factory=list)

    factory_locations: List[str] = Field(default_factory=list)
    production_capacity: Optional[str] = None
    business_type: Optional[str] = None

    # -------------------------
    # Verification metadata (set by SupplierAgent, not the LLM)
    # -------------------------
    website_verified: bool = False
    reputation_flags: List[str] = Field(default_factory=list)
