"""시간 유틸리티."""

from __future__ import annotations

from datetime import datetime


def now_compact() -> str:
    """파일명에 사용 가능한 타임스탬프를 반환한다.

    Returns:
        str: YYYYMMDD_HHMMSS 형식 문자열.
    """

    return datetime.now().strftime("%Y%m%d_%H%M%S")
