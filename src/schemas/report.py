"""보고서 스키마."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


ReportSectionHeading = Literal[
    "회사 개요",
    "시장 및 산업 분석",
    "경쟁 구도 분석",
    "주요 리스크",
    "투자 판단",
    "추가 확인 필요 사항",
]


class ReportSection(BaseModel):
    """보고서 단일 섹션."""

    heading: ReportSectionHeading
    body: str = Field(min_length=1)


class ReportOutput(BaseModel):
    """투자 보고서 작성 에이전트 출력 스키마."""

    title: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    sections: list[ReportSection] = Field(default_factory=list)
    conclusion: str = Field(min_length=1)
    source_appendix: list[SourceItem] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
