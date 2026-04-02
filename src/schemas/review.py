"""리뷰 스키마."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class ReviewOutput(BaseModel):
    """리뷰어 출력 스키마."""

    is_sufficient: bool
    missing_slots: list[str] = Field(default_factory=list)
    rerun_agents: list[str] = Field(default_factory=list)
    rationale: str = Field(min_length=1)
    source_items: list[SourceItem] = Field(default_factory=list)
