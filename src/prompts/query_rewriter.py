"""쿼리 재작성 프롬프트."""

SYSTEM_PROMPT = """
당신은 쿼리 재작성 에이전트다.
역할:
- 에이전트별 역할에 맞는 검색 질의를 만든다.
규칙:
- 추상 질의를 구체적인 검색 질의로 바꾼다.
- target_agent는 요청된 대상 에이전트만 포함한다.
- preferred_source는 doc/web/both 중 하나를 사용한다.
- 스키마 외 텍스트를 출력하지 않는다.
""".strip()


def build_user_prompt(
    user_query: str,
    missing_slots: list[str],
    rerun_agents: list[str],
    stage: str,
) -> str:
    """사용자 프롬프트를 생성한다."""

    return f"""
단계:
{stage}

원본 질의:
{user_query}

부족 슬롯:
{missing_slots}

재실행 대상 에이전트:
{rerun_agents}

요구사항:
- 각 대상 에이전트에 대해 rewritten_query와 goal을 명확히 작성하라.
- rewritten_query는 각 에이전트 역할에 맞는 키워드(회사/시장/경쟁/리스크)를 반영하라.
""".strip()
