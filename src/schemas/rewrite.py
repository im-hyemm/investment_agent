"""쿼리 재작성 스키마."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.common import SourceItem


class RewriteInstruction(BaseModel):
    """에이전트별 재작성 지시 항목."""

    target_agent: str = Field(min_length=1)
    rewritten_query: str = Field(min_length=1)
    preferred_source: Literal["doc", "web", "both"]
    goal: str = Field(min_length=1)


class QueryRewriteOutput(BaseModel):
    """쿼리 재작성 에이전트 출력 스키마."""

    instructions: list[RewriteInstruction] = Field(default_factory=list)
    source_items: list[SourceItem] = Field(default_factory=list)
