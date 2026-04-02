"""회사 분석 스키마."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class CompanyResearchOutput(BaseModel):
    """회사 리서처 출력 스키마."""

    company_overview: str = Field(min_length=1)
    major_business_segments: list[str] = Field(default_factory=list)
    revenue_drivers: list[str] = Field(default_factory=list)
    key_claims: list[str] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
