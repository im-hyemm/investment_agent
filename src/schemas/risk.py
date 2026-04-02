"""리스크 분석 스키마."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class RiskItem(BaseModel):
    """리스크 단일 항목."""

    category: Literal[
        "사업 리스크",
        "업황 리스크",
        "실행 리스크",
        "재무 리스크",
        "규제/지정학 리스크",
    ]
    description: str = Field(min_length=1)
    severity: Literal["낮음", "보통", "높음"]


class RiskAnalysisOutput(BaseModel):
    """위험 확인 에이전트 출력 스키마."""

    risk_items: list[RiskItem] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
