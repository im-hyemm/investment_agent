"""LLM/임베딩 생성 및 structured 호출 서비스."""

from __future__ import annotations

import logging
from typing import TypeVar

from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel

from src.settings import Settings


TModel = TypeVar("TModel", bound=BaseModel)
LOGGER = logging.getLogger(__name__)


def create_chat_model(settings: Settings, temperature: float = 0.1) -> ChatOpenAI:
    """채팅 모델 인스턴스를 생성한다.

    Args:
        settings: 앱 설정.
        temperature: 샘플링 온도.

    Returns:
        ChatOpenAI: 채팅 모델.
    """

    return ChatOpenAI(
        api_key=settings.openai_api_key,
        model=settings.openai_chat_model,
        temperature=temperature,
    )


def create_embedding_model(settings: Settings) -> OpenAIEmbeddings:
    """임베딩 모델 인스턴스를 생성한다.

    Args:
        settings: 앱 설정.

    Returns:
        OpenAIEmbeddings: 임베딩 모델.
    """

    return OpenAIEmbeddings(
        api_key=settings.openai_api_key,
        model=settings.openai_embedding_model,
    )


def invoke_structured(
    model: ChatOpenAI,
    model_cls: type[TModel],
    messages: list[BaseMessage],
    retries: int = 2,
) -> TModel:
    """Pydantic 스키마로 structured output을 강제 호출한다.

    Args:
        model: 채팅 모델.
        model_cls: 출력 스키마 타입.
        messages: 대화 메시지 목록.
        retries: 실패 시 재시도 횟수.

    Returns:
        TModel: 검증된 스키마 객체.

    Raises:
        ValueError: 재시도 후에도 파싱 실패한 경우.
    """

    structured_model = model.with_structured_output(model_cls)
    last_error: Exception | None = None

    for attempt in range(retries + 1):
        try:
            response = structured_model.invoke(messages)
            if isinstance(response, model_cls):
                return response
            return model_cls.model_validate(response)
        except Exception as exc:  # pylint: disable=broad-except
            last_error = exc
            LOGGER.warning(
                "Structured 출력 파싱 실패 (시도 %s/%s): %s",
                attempt + 1,
                retries + 1,
                exc,
            )

    raise ValueError(f"Structured output 생성 실패: {last_error}")
