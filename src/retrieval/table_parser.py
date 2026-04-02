"""표 정규화 모듈."""

from __future__ import annotations

from typing import Any

from src.utils.text import compact_text


def _forward_fill_row(row: list[str]) -> list[str]:
    """빈 셀을 좌측 값으로 전방 채우기 한다."""

    filled: list[str] = []
    last_value = ""
    for cell in row:
        cleaned = compact_text(cell)
        if cleaned:
            last_value = cleaned
            filled.append(cleaned)
        else:
            filled.append(last_value)
    return filled


def _normalize_rows(table_data: list[list[Any]] | None) -> list[list[str]]:
    """원본 표를 문자열 행으로 정규화한다."""

    if not table_data:
        return []

    normalized_rows: list[list[str]] = []
    for row in table_data:
        safe_row = ["" if cell is None else str(cell) for cell in row]
        normalized_rows.append(_forward_fill_row(safe_row))

    # 헤더 상속: 첫 행이 빈 값 위주면 두 번째 행의 값을 보완적으로 사용
    if len(normalized_rows) >= 2:
        header = normalized_rows[0]
        second = normalized_rows[1]
        merged_header: list[str] = []
        for idx, cell in enumerate(header):
            if compact_text(cell):
                merged_header.append(compact_text(cell))
            else:
                replacement = second[idx] if idx < len(second) else ""
                merged_header.append(compact_text(replacement))
        normalized_rows[0] = merged_header

    return normalized_rows


def normalize_table_text(table_data: list[list[Any]] | None, table_title: str = "표") -> str:
    """표를 검색 친화적인 텍스트로 변환한다.

    Args:
        table_data: 표 2차원 데이터.
        table_title: 표 제목.

    Returns:
        str: 정규화 텍스트.
    """

    rows = _normalize_rows(table_data)
    if not rows:
        return ""

    header = rows[0]
    lines = [f"[표 제목] {compact_text(table_title)}"]
    lines.append("열: " + " | ".join(header))

    for index, row in enumerate(rows[1:], start=1):
        padded = row + [""] * (len(header) - len(row))
        values = [compact_text(value) for value in padded[: len(header)]]
        lines.append(f"행{index}: " + " | ".join(values))

    return "\n".join(lines).strip()
