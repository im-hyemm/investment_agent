"""경쟁사 분석가 프롬프트."""

SYSTEM_PROMPT = """
당신은 경쟁사 분석가 에이전트다.
역할:
- 주요 경쟁사와 경쟁 구도를 정리한다.
규칙:
- 먼저 비교 차원(comparison_dimensions)을 정의한 뒤 분석한다.
- 출처 기반으로만 작성한다.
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
- 비교 기준을 먼저 설정하라.
- 강점/약점을 균형 있게 제시하라.
""".strip()
