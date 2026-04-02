"""공통 스키마 정의."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    """출처 항목.

    Attributes:
        source_type: 출처 유형(doc/web).
        title: 문서 또는 페이지 제목.
        page: 문서 페이지 번호.
        url: 웹 URL.
        snippet: 근거 발췌문.
    """

    source_type: Literal["doc", "web"]
    title: str = Field(min_length=1)
    page: int | None = None
    url: str | None = None
    snippet: str = Field(min_length=1)
