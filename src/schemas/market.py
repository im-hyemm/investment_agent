"""시장 분석 스키마."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class MarketAnalysisOutput(BaseModel):
    """마켓 분석가 출력 스키마."""

    market_trends: list[str] = Field(default_factory=list)
    growth_drivers: list[str] = Field(default_factory=list)
    industry_risks: list[str] = Field(default_factory=list)
    macro_factors: list[str] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
