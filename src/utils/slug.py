"""슬러그 유틸리티."""

from __future__ import annotations

import re


def slugify(text: str, default: str = "query") -> str:
    """문자열을 파일명용 슬러그로 변환한다.

    Args:
        text: 원본 문자열.
        default: 비어 있을 때 기본값.

    Returns:
        str: 소문자 슬러그 문자열.
    """

    normalized = re.sub(r"\s+", "-", text.strip().lower())
    normalized = re.sub(r"[^a-z0-9가-힣\-_]", "", normalized)
    normalized = normalized.strip("-")
    return normalized[:60] if normalized else default
