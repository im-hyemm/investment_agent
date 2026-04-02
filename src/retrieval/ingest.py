"""인제스트 모듈."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from langchain_core.documents import Document

from src.retrieval.chunkers import ChunkingConfig, ChunkRecord, chunk_raw_blocks, dedupe_chunk_records
from src.retrieval.embeddings import get_embeddings
from src.retrieval.loaders import HybridPdfLoader
from src.retrieval.vector_store import FaissVectorStore
from src.settings import Settings


LOGGER = logging.getLogger(__name__)


def _write_chunks_jsonl(chunks: list[ChunkRecord], output_path: Path) -> None:
    """청크 목록을 JSONL로 저장한다."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False) + "\n")


def _to_documents(chunks: list[ChunkRecord]) -> list[Document]:
    """청크를 LangChain Document 목록으로 변환한다."""

    documents: list[Document] = []
    for chunk in chunks:
        documents.append(
            Document(
                page_content=chunk.text,
                metadata={
                    "document_id": chunk.document_id,
                    "source_name": chunk.source_name,
                    "page_number": chunk.page_number,
                    "section_title": chunk.section_title,
                    "chunk_id": chunk.chunk_id,
                    "chunk_type": chunk.chunk_type,
                    "block_order": chunk.block_order,
                },
            )
        )
    return documents


def build_or_rebuild_index(settings: Settings, pdf_path: Path) -> None:
    """PDF를 인제스트해 청크/인덱스를 생성한다."""

    LOGGER.info("PDF 인제스트를 시작합니다: %s", pdf_path)

    loader = HybridPdfLoader()
    raw_blocks = loader.load(pdf_path)

    config = ChunkingConfig(
        chunk_size_text=settings.chunk_size_text,
        chunk_size_table=settings.chunk_size_table,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = chunk_raw_blocks(raw_blocks, config)
    deduped_chunks = dedupe_chunk_records(chunks)
    if len(deduped_chunks) != len(chunks):
        LOGGER.info(
            "청크 dedupe 적용: before=%s, after=%s, removed=%s",
            len(chunks),
            len(deduped_chunks),
            len(chunks) - len(deduped_chunks),
        )
    chunks = deduped_chunks
    _write_chunks_jsonl(chunks, settings.chunks_path)

    embeddings = get_embeddings(settings)
    vector_store = FaissVectorStore(
        index_dir=settings.index_dir,
        embeddings=embeddings,
        search_mode=settings.search_mode,
        hybrid_fetch_k_multiplier=settings.hybrid_fetch_k_multiplier,
        hybrid_rrf_k=settings.hybrid_rrf_k,
        hybrid_vector_weight=settings.hybrid_vector_weight,
        hybrid_keyword_weight=settings.hybrid_keyword_weight,
        bm25_k1=settings.bm25_k1,
        bm25_b=settings.bm25_b,
    )
    vector_store.build_index(_to_documents(chunks))

    LOGGER.info(
        "인제스트가 완료되었습니다. 블록=%s, 청크=%s, 인덱스=%s",
        len(raw_blocks),
        len(chunks),
        settings.index_dir,
    )


def ensure_index(settings: Settings, pdf_path: Path, rebuild_index: bool = False) -> None:
    """필요 시 인덱스를 생성한다."""

    faiss_index_file = settings.index_dir / "index.faiss"
    if rebuild_index or not faiss_index_file.exists():
        build_or_rebuild_index(settings, pdf_path)
    else:
        LOGGER.info("기존 인덱스를 사용합니다: %s", settings.index_dir)
