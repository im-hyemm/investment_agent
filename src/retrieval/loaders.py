"""PDF 로딩 모듈."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import fitz  # type: ignore
import pdfplumber

from src.retrieval.table_parser import normalize_table_text
from src.utils.text import compact_text


BBox = tuple[float, float, float, float]


def _bbox_area(bbox: BBox) -> float:
    """bbox 넓이를 계산한다."""

    x0, y0, x1, y1 = bbox
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def _bbox_intersection_area(first: BBox, second: BBox) -> float:
    """두 bbox의 교차 넓이를 계산한다."""

    x0 = max(first[0], second[0])
    y0 = max(first[1], second[1])
    x1 = min(first[2], second[2])
    y1 = min(first[3], second[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return (x1 - x0) * (y1 - y0)


def _bbox_overlap_ratio(target: BBox, reference: BBox) -> float:
    """target bbox 기준 겹침 비율을 계산한다."""

    target_area = _bbox_area(target)
    if target_area <= 0:
        return 0.0
    return _bbox_intersection_area(target, reference) / target_area


@dataclass
class RawBlock:
    """로더가 반환하는 원시 블록."""

    document_id: str
    source_name: str
    page_number: int
    section_title: str
    block_order: int
    chunk_type: str
    text: str


class BasePdfLoader(Protocol):
    """PDF 로더 프로토콜."""

    def load(self, pdf_path: Path) -> list[RawBlock]:
        """PDF를 읽어 RawBlock 리스트를 반환한다."""


class HybridPdfLoader:
    """텍스트/표를 함께 추출하는 기본 로더."""

    def _guess_section_title(self, page_text: str) -> str:
        """페이지 텍스트에서 섹션 제목을 추정한다."""

        for line in page_text.splitlines():
            candidate = compact_text(line)
            if 3 <= len(candidate) <= 80:
                return candidate
        return "섹션 제목 미상"

    def _extract_tables_with_bbox(self, table_page: Any) -> list[tuple[int, list[list[Any]] | None, BBox | None]]:
        """표 데이터와 bbox를 함께 추출한다."""

        table_entries: list[tuple[int, list[list[Any]] | None, BBox | None]] = []

        detected_tables: list[Any] = []
        try:
            detected_tables = table_page.find_tables() or []
        except Exception:
            detected_tables = []

        if detected_tables:
            for index, detected in enumerate(detected_tables, start=1):
                try:
                    table_data = detected.extract()
                except Exception:
                    table_data = None

                bbox: BBox | None = None
                raw_bbox = getattr(detected, "bbox", None)
                if isinstance(raw_bbox, tuple) and len(raw_bbox) == 4:
                    bbox = (
                        float(raw_bbox[0]),
                        float(raw_bbox[1]),
                        float(raw_bbox[2]),
                        float(raw_bbox[3]),
                    )
                table_entries.append((index, table_data, bbox))
            return table_entries

        # find_tables 실패 시 기존 경로로 폴백한다.
        extracted_tables = table_page.extract_tables() or []
        for index, table_data in enumerate(extracted_tables, start=1):
            table_entries.append((index, table_data, None))
        return table_entries

    def load(self, pdf_path: Path) -> list[RawBlock]:
        """PDF에서 텍스트/표 블록을 추출한다.

        Args:
            pdf_path: PDF 경로.

        Returns:
            list[RawBlock]: 추출된 원시 블록.
        """

        blocks: list[RawBlock] = []
        document_id = pdf_path.stem
        source_name = pdf_path.name

        with fitz.open(pdf_path) as text_doc, pdfplumber.open(str(pdf_path)) as table_doc:
            for page_index, page in enumerate(text_doc, start=1):
                page_text = page.get_text("text")
                section_title = self._guess_section_title(page_text)
                block_order = 0

                try:
                    table_page = table_doc.pages[page_index - 1]
                    table_entries = self._extract_tables_with_bbox(table_page)
                except Exception:
                    table_entries = []

                table_bboxes = [bbox for _, _, bbox in table_entries if bbox is not None]

                for raw in page.get_text("blocks"):
                    raw_text = ""
                    if len(raw) >= 5:
                        raw_text = compact_text(str(raw[4]))
                    if len(raw_text) < 20:
                        continue

                    block_bbox: BBox | None = None
                    if len(raw) >= 4:
                        block_bbox = (
                            float(raw[0]),
                            float(raw[1]),
                            float(raw[2]),
                            float(raw[3]),
                        )

                    # 표 bbox와 충분히 겹치는 텍스트 블록은 제외한다.
                    if block_bbox is not None and any(
                        _bbox_overlap_ratio(block_bbox, table_bbox) >= 0.2 for table_bbox in table_bboxes
                    ):
                        continue

                    block_order += 1
                    blocks.append(
                        RawBlock(
                            document_id=document_id,
                            source_name=source_name,
                            page_number=page_index,
                            section_title=section_title,
                            block_order=block_order,
                            chunk_type="text",
                            text=raw_text,
                        )
                    )

                for table_index, table, _bbox in table_entries:
                    normalized = normalize_table_text(
                        table_data=table,
                        table_title=f"페이지 {page_index} 표 {table_index}",
                    )
                    if len(compact_text(normalized)) < 20:
                        continue

                    block_order += 1
                    blocks.append(
                        RawBlock(
                            document_id=document_id,
                            source_name=source_name,
                            page_number=page_index,
                            section_title=section_title,
                            block_order=block_order,
                            chunk_type="table",
                            text=normalized,
                        )
                    )

        return blocks
