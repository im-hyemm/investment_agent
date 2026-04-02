"""경쟁사 분석 스키마."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class CompetitorAnalysisOutput(BaseModel):
    """경쟁사 분석가 출력 스키마."""

    major_competitors: list[str] = Field(default_factory=list)
    comparison_dimensions: list[str] = Field(default_factory=list)
    competitive_strengths: list[str] = Field(default_factory=list)
    competitive_weaknesses: list[str] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
