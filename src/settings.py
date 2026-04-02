"""애플리케이션 설정 모듈."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


load_dotenv(encoding="utf-8-sig")


class Settings(BaseSettings):
    """환경 변수 기반 설정 객체.

    Attributes:
        openai_api_key: OpenAI API 키.
        openai_chat_model: 채팅 모델명.
        openai_embedding_model: 임베딩 모델명.
        vector_store_type: 벡터 저장소 타입.
        search_mode: 문서 검색 모드(`hybrid`, `vector`, `keyword`).
        chunk_size_text: 텍스트 청크 크기.
        chunk_size_table: 표 청크 크기.
        chunk_overlap: 청크 오버랩 크기.
        hybrid_fetch_k_multiplier: 하이브리드 후보 확장 배수.
        hybrid_rrf_k: RRF 융합 상수.
        hybrid_vector_weight: 하이브리드에서 벡터 랭크 가중치.
        hybrid_keyword_weight: 하이브리드에서 키워드 랭크 가중치.
        bm25_k1: BM25 k1 파라미터.
        bm25_b: BM25 b 파라미터.
        retrieval_top_k: 기본 검색 개수.
        max_review_loops: 리뷰 재시도 최대 횟수.
        data_dir: 데이터 디렉토리 경로.
        processed_dir: 전처리 산출물 디렉토리 경로.
        index_dir: 벡터 인덱스 디렉토리 경로.
        chunks_path: 청크 JSONL 경로.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8-sig",
        case_sensitive=False,
        extra="ignore",
    )

    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    openai_chat_model: str = Field(default="gpt-4o-mini", alias="OPENAI_CHAT_MODEL")
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        alias="OPENAI_EMBEDDING_MODEL",
    )
    vector_store_type: str = Field(default="faiss", alias="VECTOR_STORE_TYPE")
    search_mode: str = Field(default="hybrid", alias="SEARCH_MODE")
    chunk_size_text: int = Field(default=1200, alias="CHUNK_SIZE_TEXT")
    chunk_size_table: int = Field(default=1800, alias="CHUNK_SIZE_TABLE")
    chunk_overlap: int = Field(default=150, alias="CHUNK_OVERLAP")
    hybrid_fetch_k_multiplier: int = Field(default=6, alias="HYBRID_FETCH_K_MULTIPLIER")
    hybrid_rrf_k: int = Field(default=60, alias="HYBRID_RRF_K")
    hybrid_vector_weight: float = Field(default=1.0, alias="HYBRID_VECTOR_WEIGHT")
    hybrid_keyword_weight: float = Field(default=1.0, alias="HYBRID_KEYWORD_WEIGHT")
    bm25_k1: float = Field(default=1.5, alias="BM25_K1")
    bm25_b: float = Field(default=0.75, alias="BM25_B")
    retrieval_top_k: int = Field(default=5, alias="RETRIEVAL_TOP_K")
    max_review_loops: int = Field(default=2, alias="MAX_REVIEW_LOOPS")

    data_dir: Path = Path("data")
    processed_dir: Path = Path("data/processed")
    index_dir: Path = Path("data/processed/index")
    chunks_path: Path = Path("data/processed/chunks.jsonl")


_cached_settings: Settings | None = None


def get_settings() -> Settings:
    """설정 객체를 캐싱하여 반환한다.

    Returns:
        Settings: 검증된 설정 객체.
    """

    global _cached_settings
    if _cached_settings is None:
        _cached_settings = Settings()
    return _cached_settings
