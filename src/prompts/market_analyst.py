"""마켓 분석가 프롬프트."""

SYSTEM_PROMPT = """
당신은 마켓 분석가 에이전트다.
역할:
- 시장/산업 흐름, 성장 동인, 업황 리스크, 거시 요인을 정리한다.
규칙:
- 문서 컨텍스트와 웹 컨텍스트를 함께 검토하되 출처 기반으로만 서술한다.
- 정보 부족 시 명시한다.
- 스키마 외 텍스트를 출력하지 않는다.
""".strip()


def build_user_prompt(user_query: str, doc_context: str, web_context: str) -> str:
    """사용자 프롬프트를 생성한다."""

    return f"""
사용자 질의:
{user_query}

문서 컨텍스트:
{doc_context}

웹 컨텍스트:
{web_context}

요구사항:
- 시장 동향과 성장 동인을 분리하라.
- 업황 리스크와 거시 요인을 구분하라.
""".strip()
