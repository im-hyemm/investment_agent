"""옵션형 실API 통합 테스트."""

import os

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from src.schemas.review import ReviewOutput
from src.services.llm_factory import create_chat_model, invoke_structured
from src.settings import Settings
from src.tools.web_search import web_search


pytestmark = pytest.mark.integration


@pytest.mark.integration
def test_live_structured_output_and_web_search() -> None:
    """실제 OpenAI + 웹 검색 통합 경로를 점검한다."""

    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY가 없어 통합 테스트를 건너뜁니다.")

    settings = Settings()
    model = create_chat_model(settings)

    output = invoke_structured(
        model=model,
        model_cls=ReviewOutput,
        messages=[
            SystemMessage(content="스키마에 맞춰 출력하라."),
            HumanMessage(
                content=(
                    "is_sufficient=true, missing_slots=[], rerun_agents=[], "
                    "rationale='충분' 형태로만 답하라"
                )
            ),
        ],
        retries=1,
    )
    assert isinstance(output, ReviewOutput)

    results = web_search("Samsung Electronics market outlook", top_k=2)
    assert isinstance(results, list)
