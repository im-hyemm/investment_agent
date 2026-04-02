"""재시도 유틸리티."""

from __future__ import annotations

import time
from typing import Callable, TypeVar


T = TypeVar("T")


def retry_call(func: Callable[[], T], retries: int = 2, delay_seconds: float = 0.5) -> T:
    """함수 실행을 재시도한다.

    Args:
        func: 실행할 함수.
        retries: 최대 재시도 횟수.
        delay_seconds: 재시도 간 대기 시간.

    Returns:
        T: 함수 반환값.

    Raises:
        Exception: 마지막 시도에서 발생한 예외.
    """

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return func()
        except Exception as exc:  # pylint: disable=broad-except
            last_error = exc
            if attempt < retries:
                time.sleep(delay_seconds)
    if last_error is None:
        raise RuntimeError("재시도 실패: 알 수 없는 오류")
    raise last_error
