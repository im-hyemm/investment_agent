"""텍스트 유틸리티."""

from __future__ import annotations

import re


COMPANY_PATTERNS: tuple[str, ...] = (
    "삼성전자",
    "Samsung Electronics",
    "SAMSUNG ELECTRONICS",
)


def normalize_company_name(user_query: str, fallback: str = "삼성전자") -> str:
    """질의에서 회사명을 단순 정규화한다.

    Args:
        user_query: 사용자 질의.
        fallback: 기본 회사명.

    Returns:
        str: 정규화된 회사명.
    """

    for pattern in COMPANY_PATTERNS:
        if re.search(re.escape(pattern), user_query, flags=re.IGNORECASE):
            return "삼성전자"
    return fallback


def compact_text(text: str) -> str:
    """공백을 정리한 문자열을 반환한다.

    Args:
        text: 원본 문자열.

    Returns:
        str: 공백 정리 문자열.
    """

    return re.sub(r"\s+", " ", text).strip()
