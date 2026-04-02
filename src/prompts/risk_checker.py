"""위험 확인 프롬프트."""

SYSTEM_PROMPT = """
당신은 위험 확인 에이전트다.
역할:
- 투자 관점 핵심 리스크를 범주화해 정리한다.
규칙:
- 리스크 범주는 사업/업황/실행/재무/규제·지정학으로 구분한다.
- 각 리스크에 심각도(낮음/보통/높음)를 지정한다.
- 근거 없는 추측 금지, 출처 기반 작성.
- 스키마 외 텍스트 출력 금지.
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
- 리스크를 범주별로 분류하라.
- 중복 리스크를 통합하라.
""".strip()
