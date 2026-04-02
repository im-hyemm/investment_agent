"""벡터 저장소 테스트."""

from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document

import src.retrieval.vector_store as vector_store_module
from src.retrieval.vector_store import FaissVectorStore


class DummyEmbeddings:
    """테스트용 임베딩."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            lowered = text.lower()
            if "반도체" in lowered or "ds" in lowered:
                vectors.append([1.0, 0.0, 0.0])
            elif "스마트폰" in lowered or "dx" in lowered:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        # 벡터 검색이 반도체 쪽으로 기울도록 고정 벡터를 반환한다.
        return [1.0, 0.0, 0.0]

    def __call__(self, text: str) -> list[float]:
        return self.embed_query(text)


def _build_docs() -> list[Document]:
    return [
        Document(
            page_content="DX 부문 스마트폰 TV 가전 매출 데이터",
            metadata={
                "document_id": "doc1",
                "source_name": "report.pdf",
                "page_number": 10,
                "section_title": "DX",
                "chunk_id": "chunk_dx",
                "chunk_type": "text",
            },
        ),
        Document(
            page_content="DS 부문 반도체 HBM DRAM 매출 데이터",
            metadata={
                "document_id": "doc1",
                "source_name": "report.pdf",
                "page_number": 11,
                "section_title": "DS",
                "chunk_id": "chunk_ds",
                "chunk_type": "text",
            },
        ),
    ]


def test_vector_mode_uses_similarity_only(tmp_path: Path) -> None:
    """vector 모드에서는 임베딩 유사도 결과를 그대로 따른다."""

    store = FaissVectorStore(
        index_dir=tmp_path / "vector_index",
        embeddings=DummyEmbeddings(),  # type: ignore[arg-type]
        search_mode="vector",
    )
    store.build_index(_build_docs())

    results = store.search(query="스마트폰 매출", top_k=1)

    assert results
    assert results[0]["chunk_id"] == "chunk_ds"


def test_hybrid_mode_recovers_keyword_hit(tmp_path: Path) -> None:
    """hybrid 모드에서는 키워드 매칭 결과를 함께 반영한다."""

    store = FaissVectorStore(
        index_dir=tmp_path / "hybrid_index",
        embeddings=DummyEmbeddings(),  # type: ignore[arg-type]
        search_mode="hybrid",
        hybrid_vector_weight=1.0,
        hybrid_keyword_weight=3.0,
        hybrid_fetch_k_multiplier=4,
    )
    store.build_index(_build_docs())

    results = store.search(query="스마트폰 매출", top_k=1)

    assert results
    assert results[0]["chunk_id"] == "chunk_dx"


def test_tokenize_uses_okt_nouns_only(monkeypatch, tmp_path: Path) -> None:
    """Okt가 있으면 nouns() 결과만 키워드로 사용한다."""

    class FakeOkt:
        def nouns(self, text: str) -> list[str]:
            return ["삼성전자", "DX", "매출", "a", "1"]

    monkeypatch.setattr(vector_store_module, "Okt", FakeOkt)

    store = FaissVectorStore(
        index_dir=tmp_path / "okt_index",
        embeddings=DummyEmbeddings(),  # type: ignore[arg-type]
        search_mode="hybrid",
    )
    tokens = store._tokenize("임의 텍스트")

    assert tokens == ["삼성전자", "dx", "매출"]
