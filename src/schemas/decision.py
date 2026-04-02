"""투자 판단 스키마."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class InvestmentDecisionOutput(BaseModel):
    """투자 판단 에이전트 출력 스키마."""

    investment_points: list[str] = Field(default_factory=list)
    concern_points: list[str] = Field(default_factory=list)
    additional_checks: list[str] = Field(default_factory=list)
    final_decision: Literal["긍정", "중립", "보수적 접근"]
    rationale: str = Field(min_length=1)
    confidence_score: float = Field(ge=0.0, le=1.0)
    source_items: list[SourceItem] = Field(default_factory=list)
