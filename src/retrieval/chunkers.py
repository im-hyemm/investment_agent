"""청킹 모듈."""

from __future__ import annotations

from collections import defaultdict

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

from src.retrieval.loaders import RawBlock
from src.utils.text import compact_text


class ChunkRecord(BaseModel):
    """검색용 청크 레코드."""

    document_id: str
    source_name: str
    page_number: int
    section_title: str
    chunk_type: str
    block_order: int
    chunk_id: str
    text: str


class ChunkingConfig(BaseModel):
    """청킹 설정."""

    chunk_size_text: int = 1200
    chunk_size_table: int = 1800
    chunk_overlap: int = 150
    min_chunk_length: int = 30


def _split_text(text: str, size: int, overlap: int) -> list[str]:
    """재귀 분할기로 텍스트를 분리한다."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [compact_text(chunk) for chunk in splitter.split_text(text) if compact_text(chunk)]


def chunk_raw_blocks(raw_blocks: list[RawBlock], config: ChunkingConfig) -> list[ChunkRecord]:
    """원시 블록을 청크로 변환한다.

    Args:
        raw_blocks: 로딩된 원시 블록 목록.
        config: 청킹 설정.

    Returns:
        list[ChunkRecord]: 청크 목록.
    """

    grouped_text: dict[tuple[str, int, str], list[RawBlock]] = defaultdict(list)
    table_blocks: list[RawBlock] = []

    for block in raw_blocks:
        if block.chunk_type == "table":
            table_blocks.append(block)
        else:
            key = (block.document_id, block.page_number, block.section_title)
            grouped_text[key].append(block)

    chunk_records: list[ChunkRecord] = []
    chunk_counter = 0

    # 1순위: 섹션 기반 텍스트 청킹
    for key, blocks in grouped_text.items():
        document_id, page_number, section_title = key
        ordered_blocks = sorted(blocks, key=lambda item: item.block_order)
        merged_text = "\n".join(block.text for block in ordered_blocks)
        pieces = _split_text(
            text=merged_text,
            size=config.chunk_size_text,
            overlap=config.chunk_overlap,
        )

        for piece in pieces:
            if len(piece) < config.min_chunk_length:
                continue
            chunk_counter += 1
            chunk_records.append(
                ChunkRecord(
                    document_id=document_id,
                    source_name=ordered_blocks[0].source_name,
                    page_number=page_number,
                    section_title=section_title,
                    chunk_type="text",
                    block_order=ordered_blocks[0].block_order,
                    chunk_id=f"chunk_{chunk_counter:06d}",
                    text=piece,
                )
            )

    # 표는 별도 정책으로 청킹
    for block in sorted(table_blocks, key=lambda item: (item.page_number, item.block_order)):
        table_pieces = _split_text(
            text=block.text,
            size=config.chunk_size_table,
            overlap=max(0, config.chunk_overlap // 2),
        )
        for piece in table_pieces:
            if len(piece) < config.min_chunk_length:
                continue
            chunk_counter += 1
            chunk_records.append(
                ChunkRecord(
                    document_id=block.document_id,
                    source_name=block.source_name,
                    page_number=block.page_number,
                    section_title=block.section_title,
                    chunk_type="table",
                    block_order=block.block_order,
                    chunk_id=f"chunk_{chunk_counter:06d}",
                    text=piece,
                )
            )

    return chunk_records


def dedupe_chunk_records(chunks: list[ChunkRecord]) -> list[ChunkRecord]:
    """정규화 텍스트 기준 exact 중복 청크를 제거한다."""

    seen_keys: set[tuple[str, str, str]] = set()
    deduped: list[ChunkRecord] = []

    for chunk in chunks:
        normalized_text = compact_text(chunk.text)
        if not normalized_text:
            continue
        dedupe_key = (chunk.document_id, chunk.chunk_type, normalized_text)
        if dedupe_key in seen_keys:
            continue
        seen_keys.add(dedupe_key)
        deduped.append(chunk)

    reindexed: list[ChunkRecord] = []
    for index, chunk in enumerate(deduped, start=1):
        reindexed.append(
            chunk.model_copy(
                update={
                    "chunk_id": f"chunk_{index:06d}",
                    "text": compact_text(chunk.text),
                }
            )
        )
    return reindexed
