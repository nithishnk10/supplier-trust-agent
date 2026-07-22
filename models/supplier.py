from pydantic import BaseModel, HttpUrl
from typing import Optional


class Supplier(BaseModel):
    company: str
    website: HttpUrl
    domain: str
    title: str
    snippet: Optional[str] = None