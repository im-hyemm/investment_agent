"""벡터 저장소 모듈."""

from __future__ import annotations

import logging
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Protocol

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

try:
    from konlpy.tag import Okt
except Exception:  # pragma: no cover - optional dependency/runtime path
    Okt = None  # type: ignore[assignment]


_TOKEN_PATTERN = re.compile(r"[0-9A-Za-z가-힣]+")
LOGGER = logging.getLogger(__name__)


class BaseVectorStore(Protocol):
    """벡터 저장소 인터페이스."""

    def build_index(self, documents: list[Document]) -> None:
        """인덱스를 생성한다."""

    def load(self) -> None:
        """저장된 인덱스를 로드한다."""

    def search(self, query: str, top_k: int, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """유사도 검색을 수행한다."""


class FaissVectorStore:
    """FAISS + BM25 하이브리드 검색 저장소 구현."""

    def __init__(
        self,
        index_dir: Path,
        embeddings: OpenAIEmbeddings,
        search_mode: str = "hybrid",
        hybrid_fetch_k_multiplier: int = 6,
        hybrid_rrf_k: int = 60,
        hybrid_vector_weight: float = 1.0,
        hybrid_keyword_weight: float = 1.0,
        bm25_k1: float = 1.5,
        bm25_b: float = 0.75,
    ):
        self.index_dir = index_dir
        self.embeddings = embeddings
        self.search_mode = self._normalize_search_mode(search_mode)
        self.hybrid_fetch_k_multiplier = max(2, hybrid_fetch_k_multiplier)
        self.hybrid_rrf_k = max(1, hybrid_rrf_k)
        self.hybrid_vector_weight = max(0.0, hybrid_vector_weight)
        self.hybrid_keyword_weight = max(0.0, hybrid_keyword_weight)
        self.bm25_k1 = max(0.1, bm25_k1)
        self.bm25_b = min(1.0, max(0.0, bm25_b))

        self._store: FAISS | None = None
        self._keyword_docs: list[dict[str, Any]] = []
        self._keyword_postings: dict[str, list[tuple[int, int]]] = {}
        self._keyword_idf: dict[str, float] = {}
        self._keyword_avgdl: float = 1.0
        self._okt: Any | None = None
        self._okt_init_attempted = False

    @staticmethod
    def _normalize_search_mode(mode: str) -> str:
        normalized = mode.strip().lower()
        if normalized in {"vector", "keyword", "hybrid"}:
            return normalized
        return "hybrid"

    @staticmethod
    def _tokenize_with_regex(text: str) -> list[str]:
        return [token.lower() for token in _TOKEN_PATTERN.findall(text)]

    def _get_okt(self) -> Any | None:
        if self._okt_init_attempted:
            return self._okt

        self._okt_init_attempted = True
        if Okt is None:
            LOGGER.warning("konlpy가 없어 BM25 토큰화를 regex 폴백으로 수행합니다.")
            return None

        try:
            self._okt = Okt()
        except Exception as exc:  # pragma: no cover - JVM runtime dependent
            LOGGER.warning("Okt 초기화 실패로 regex 폴백을 사용합니다: %s", exc)
            self._okt = None
        return self._okt

    def _tokenize(self, text: str) -> list[str]:
        okt = self._get_okt()
        if okt is not None:
            try:
                nouns = okt.nouns(text)
                tokens = [token.strip().lower() for token in nouns if token and len(token.strip()) >= 2]
                if tokens:
                    return tokens
            except Exception as exc:  # pragma: no cover - JVM/runtime dependent
                LOGGER.warning("Okt nouns 추출 실패로 regex 폴백을 사용합니다: %s", exc)
        return self._tokenize_with_regex(text)

    @staticmethod
    def _result_key(item: dict[str, Any]) -> str:
        chunk_id = str(item.get("chunk_id", "")).strip()
        if chunk_id:
            return f"chunk:{chunk_id}"
        page = item.get("page_number")
        source = str(item.get("source_name", ""))
        chunk_type = str(item.get("chunk_type", ""))
        text_prefix = str(item.get("text", ""))[:80]
        return f"fallback:{source}|{page}|{chunk_type}|{text_prefix}"

    def _is_valid_document(self, doc: Document) -> bool:
        """임베딩 가능한 문서인지 검사한다."""

        return bool(doc.page_content and doc.page_content.strip())

    def _build_keyword_index(self) -> None:
        """FAISS docstore 기반 BM25 인메모리 인덱스를 구성한다."""

        if self._store is None:
            return

        docstore = getattr(self._store, "docstore", None)
        raw_doc_map = getattr(docstore, "_dict", {}) if docstore is not None else {}
        raw_docs: list[Document] = []
        for value in raw_doc_map.values():
            if isinstance(value, Document) and self._is_valid_document(value):
                raw_docs.append(value)

        keyword_docs: list[dict[str, Any]] = []
        postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        doc_freq: Counter[str] = Counter()
        total_doc_len = 0

        for doc in raw_docs:
            tokens = self._tokenize(doc.page_content)
            if not tokens:
                continue
            term_freq = Counter(tokens)
            doc_len = sum(term_freq.values())
            doc_index = len(keyword_docs)
            keyword_docs.append(
                {
                    "text": doc.page_content,
                    "metadata": dict(doc.metadata or {}),
                    "doc_len": doc_len,
                }
            )
            total_doc_len += doc_len

            for token, freq in term_freq.items():
                postings[token].append((doc_index, freq))
                doc_freq[token] += 1

        doc_count = len(keyword_docs)
        avgdl = total_doc_len / doc_count if doc_count > 0 else 1.0

        idf: dict[str, float] = {}
        for token, freq in doc_freq.items():
            idf[token] = math.log(((doc_count - freq + 0.5) / (freq + 0.5)) + 1.0)

        self._keyword_docs = keyword_docs
        self._keyword_postings = dict(postings)
        self._keyword_idf = idf
        self._keyword_avgdl = avgdl

    def build_index(self, documents: list[Document]) -> None:
        """문서 목록으로 인덱스를 생성해 저장한다."""

        valid_docs = [doc for doc in documents if self._is_valid_document(doc)]
        if not valid_docs:
            raise ValueError("인덱싱 가능한 문서가 없습니다.")

        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._store = FAISS.from_documents(valid_docs, self.embeddings)
        self._store.save_local(str(self.index_dir))
        self._build_keyword_index()

    def load(self) -> None:
        """저장된 인덱스를 메모리로 로드한다."""

        if not self.index_dir.exists():
            raise FileNotFoundError(f"인덱스 경로가 없습니다: {self.index_dir}")
        self._store = FAISS.load_local(
            str(self.index_dir),
            self.embeddings,
            allow_dangerous_deserialization=True,
        )
        self._build_keyword_index()

    def _metadata_match(self, metadata: dict[str, Any], filters: dict[str, Any]) -> bool:
        """메타데이터 필터 일치 여부를 검사한다."""

        for key, expected in filters.items():
            if metadata.get(key) != expected:
                return False
        return True

    def _vector_search(
        self,
        query: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
        fetch_multiplier: int = 3,
    ) -> list[dict[str, Any]]:
        if self._store is None:
            self.load()
        assert self._store is not None

        fetch_k = max(top_k * max(1, fetch_multiplier), top_k)
        try:
            pairs = self._store.similarity_search_with_score(
                query=query,
                k=fetch_k,
                filter=filters,
            )
        except TypeError:
            pairs = self._store.similarity_search_with_score(
                query=query,
                k=fetch_k,
            )

        results: list[dict[str, Any]] = []
        for doc, score in pairs:
            metadata = doc.metadata or {}
            if filters and not self._metadata_match(metadata, filters):
                continue
            results.append(
                {
                    "score": float(score),
                    "vector_score": float(score),
                    "text": doc.page_content,
                    **metadata,
                }
            )
            if len(results) >= top_k:
                break
        return results

    def _keyword_search(
        self,
        query: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        if not self._keyword_docs:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        scores: dict[int, float] = defaultdict(float)
        for token in query_tokens:
            idf = self._keyword_idf.get(token)
            if idf is None:
                continue

            for doc_index, term_freq in self._keyword_postings.get(token, []):
                doc_info = self._keyword_docs[doc_index]
                doc_len = float(doc_info["doc_len"])
                denominator = term_freq + self.bm25_k1 * (
                    1.0 - self.bm25_b + self.bm25_b * (doc_len / self._keyword_avgdl)
                )
                scores[doc_index] += idf * ((term_freq * (self.bm25_k1 + 1.0)) / denominator)

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        results: list[dict[str, Any]] = []
        for doc_index, score in ranked:
            doc_info = self._keyword_docs[doc_index]
            metadata = dict(doc_info["metadata"])
            if filters and not self._metadata_match(metadata, filters):
                continue

            results.append(
                {
                    "score": float(score),
                    "keyword_score": float(score),
                    "text": str(doc_info["text"]),
                    **metadata,
                }
            )
            if len(results) >= top_k:
                break
        return results

    def _hybrid_search(
        self,
        query: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        candidate_k = max(top_k * self.hybrid_fetch_k_multiplier, top_k)
        vector_candidates = self._vector_search(
            query=query,
            top_k=candidate_k,
            filters=filters,
            fetch_multiplier=self.hybrid_fetch_k_multiplier,
        )
        keyword_candidates = self._keyword_search(
            query=query,
            top_k=candidate_k,
            filters=filters,
        )

        fused_scores: dict[str, float] = defaultdict(float)
        merged_items: dict[str, dict[str, Any]] = {}

        for rank, item in enumerate(vector_candidates, start=1):
            key = self._result_key(item)
            fused_scores[key] += self.hybrid_vector_weight / (self.hybrid_rrf_k + rank)
            merged = merged_items.setdefault(key, dict(item))
            merged.setdefault("vector_score", item.get("vector_score", item.get("score", 0.0)))

        for rank, item in enumerate(keyword_candidates, start=1):
            key = self._result_key(item)
            fused_scores[key] += self.hybrid_keyword_weight / (self.hybrid_rrf_k + rank)
            merged = merged_items.setdefault(key, dict(item))
            merged.setdefault("keyword_score", item.get("keyword_score", item.get("score", 0.0)))
            if "text" not in merged and "text" in item:
                merged["text"] = item["text"]

        ranked_keys = sorted(
            fused_scores.keys(),
            key=lambda key: fused_scores[key],
            reverse=True,
        )

        results: list[dict[str, Any]] = []
        for key in ranked_keys:
            item = dict(merged_items[key])
            item["score"] = float(fused_scores[key])
            item["hybrid_score"] = float(fused_scores[key])
            results.append(item)
            if len(results) >= top_k:
                break
        return results

    def search(self, query: str, top_k: int, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """검색 결과를 JSON 직렬화 가능한 딕셔너리로 반환한다."""

        if not query.strip():
            return []

        mode = self.search_mode
        if mode == "vector":
            return self._vector_search(query=query, top_k=top_k, filters=filters)
        if mode == "keyword":
            return self._keyword_search(query=query, top_k=top_k, filters=filters)
        return self._hybrid_search(query=query, top_k=top_k, filters=filters)

    def rerank_hook(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """향후 rerank 확장을 위한 훅.

        현재는 입력 결과를 그대로 반환한다.
        """

        return results
