from pydantic import BaseModel, Field
from typing import List, Optional


class VerificationReport(BaseModel):

    company_name: str = Field(description="Supplier company name")

    summary: str = Field(description="Brief supplier overview")

    website: Optional[str] = None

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

    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

    products: List[str] = Field(default_factory=list)
    services: List[str] = Field(default_factory=list)

    # NEW FIELDS
    business_type: Optional[str] = None
    production_capacity: Optional[str] = None
    factory_locations: List[str] = Field(default_factory=list)

    certifications: List[str] = Field(default_factory=list)

    industries_served: List[str] = Field(default_factory=list)

    clients: List[str] = Field(default_factory=list)

    social_links: List[str] = Field(default_factory=list)

    strengths: List[str] = Field(default_factory=list)

    missing_information: List[str] = Field(default_factory=list)