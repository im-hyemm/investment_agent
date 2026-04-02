"""파일 입출력 서비스."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def _to_jsonable(value: Any) -> Any:
    """객체를 JSON 직렬화 가능한 구조로 변환한다.

    Args:
        value: 임의 객체.

    Returns:
        Any: JSON 직렬화 가능한 객체.
    """

    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    return value


def write_text(path: Path, content: str) -> None:
    """텍스트 파일을 UTF-8로 저장한다.

    Args:
        path: 파일 경로.
        content: 파일 내용.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, data: Any) -> None:
    """JSON 파일을 UTF-8로 저장한다.

    Args:
        path: 파일 경로.
        data: 저장할 데이터.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(_to_jsonable(data), file, ensure_ascii=False, indent=2)


def read_json(path: Path) -> Any:
    """JSON 파일을 UTF-8로 읽는다.

    Args:
        path: 파일 경로.

    Returns:
        Any: 파싱된 JSON 데이터.
    """

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)
