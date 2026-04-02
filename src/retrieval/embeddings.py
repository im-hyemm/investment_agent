"""임베딩 모듈."""

from __future__ import annotations

from langchain_openai import OpenAIEmbeddings

from src.services.llm_factory import create_embedding_model
from src.settings import Settings


def get_embeddings(settings: Settings) -> OpenAIEmbeddings:
    """설정에 맞는 OpenAI 임베딩 객체를 반환한다.

    Args:
        settings: 앱 설정.

    Returns:
        OpenAIEmbeddings: 임베딩 객체.
    """

    return create_embedding_model(settings)
