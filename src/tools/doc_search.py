"""문서 검색 도구."""

from __future__ import annotations

import logging
from typing import Any

from src.retrieval.vector_store import FaissVectorStore


LOGGER = logging.getLogger(__name__)
_DEFAULT_STORE: FaissVectorStore | None = None


def set_default_vector_store(store: FaissVectorStore) -> None:
    """기본 벡터 저장소를 등록한다.

    Args:
        store: 사용할 FAISS 저장소 인스턴스.
    """

    global _DEFAULT_STORE
    _DEFAULT_STORE = store


def doc_search(
    query: str,
    top_k: int = 5,
    filters: dict[str, Any] | None = None,
    chunk_type: str | None = None,
    store: FaissVectorStore | None = None,
) -> list[dict[str, Any]]:
    """벡터 인덱스에서 관련 청크를 검색한다.

    Args:
        query: 검색 질의.
        top_k: 반환 개수.
        filters: 메타데이터 필터.
        chunk_type: 청크 타입 필터(`text` 또는 `table`).
        store: 명시적 저장소(없으면 전역 기본 저장소 사용).

    Returns:
        list[dict[str, Any]]: JSON 직렬화 가능한 검색 결과.
    """

    selected_store = store or _DEFAULT_STORE
    if selected_store is None:
        raise RuntimeError("doc_search 기본 저장소가 등록되지 않았습니다.")

    if not query.strip():
        LOGGER.warning("빈 질의가 전달되어 doc_search 결과를 비웁니다.")
        return []

    merged_filters = dict(filters or {})
    if chunk_type:
        merged_filters["chunk_type"] = chunk_type

    results = selected_store.search(
        query=query,
        top_k=top_k,
        filters=merged_filters or None,
    )
    normalized: list[dict[str, Any]] = []
    for item in results:
        normalized.append(
            {
                "document_id": item.get("document_id", ""),
                "source_name": item.get("source_name", ""),
                "page_number": item.get("page_number"),
                "section_title": item.get("section_title", ""),
                "chunk_id": item.get("chunk_id", ""),
                "text": item.get("text", ""),
                "chunk_type": item.get("chunk_type", "text"),
                "score": item.get("score", 0.0),
            }
        )
    LOGGER.info(
        "doc_search query=%s top_k=%s filters=%s chunk_type=%s result_count=%s",
        query,
        top_k,
        filters,
        chunk_type,
        len(normalized),
    )
    return normalized
