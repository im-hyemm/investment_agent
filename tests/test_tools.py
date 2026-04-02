"""도구 테스트."""

from src.tools.doc_search import doc_search
from src.tools.web_search import set_web_search_provider, web_search


class FakeVectorStore:
    """doc_search 테스트용 가짜 벡터 저장소."""

    def __init__(self):
        self.received_filters = None

    def search(self, query: str, top_k: int, filters=None):
        self.received_filters = filters
        chunk_type = "text"
        if isinstance(filters, dict):
            chunk_type = str(filters.get("chunk_type", "text"))
        return [
            {
                "document_id": "doc1",
                "source_name": "samsung_report.pdf",
                "page_number": 10,
                "section_title": "사업",
                "chunk_id": "chunk_1",
                "chunk_type": chunk_type,
                "text": f"질의={query}",
                "score": 0.12,
            }
        ][:top_k]


class FailingProvider:
    """예외를 발생시키는 웹 검색 제공자."""

    def search(self, query: str, top_k: int = 5):
        raise RuntimeError("네트워크 오류")


class EmptyProvider:
    """빈 결과를 반환하는 웹 검색 제공자."""

    def search(self, query: str, top_k: int = 5):
        return []


def test_doc_search_normalized_fields() -> None:
    """doc_search가 필수 필드를 포함해 정규화하는지 확인한다."""

    store = FakeVectorStore()
    results = doc_search(
        query="삼성전자",
        top_k=1,
        store=store,
    )

    assert len(results) == 1
    item = results[0]
    assert item["document_id"] == "doc1"
    assert item["chunk_type"] == "text"
    assert "score" in item


def test_doc_search_applies_chunk_type_filter() -> None:
    """doc_search가 chunk_type 필터를 검색 조건에 반영하는지 확인한다."""

    store = FakeVectorStore()
    results = doc_search(
        query="삼성전자",
        top_k=1,
        filters={"page_number": 10},
        chunk_type="table",
        store=store,
    )

    assert len(results) == 1
    assert store.received_filters == {"page_number": 10, "chunk_type": "table"}
    assert results[0]["chunk_type"] == "table"


def test_web_search_fallback_on_error() -> None:
    """web_search 실패 시 빈 리스트로 복구되는지 확인한다."""

    set_web_search_provider(FailingProvider())
    results = web_search("테스트", top_k=3)
    assert results == []

    set_web_search_provider(EmptyProvider())
