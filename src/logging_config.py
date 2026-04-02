"""로깅 설정 모듈."""

from __future__ import annotations

import logging
from pathlib import Path


def setup_logging(log_path: Path, debug: bool = False) -> logging.Logger:
    """콘솔/파일 로거를 설정한다.

    Args:
        log_path: 로그 파일 경로.
        debug: 디버그 모드 여부.

    Returns:
        logging.Logger: 루트 로거.
    """

    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger()
    logger.handlers.clear()
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG if debug else logging.INFO)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(logging.DEBUG if debug else logging.INFO)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    logger.debug("로깅이 초기화되었습니다.")
    return logger
