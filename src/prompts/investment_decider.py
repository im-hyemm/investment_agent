"""투자 판단 프롬프트."""

SYSTEM_PROMPT = """
당신은 투자 판단 에이전트다.
역할:
- 회사/시장/경쟁/리스크 분석을 종합해 투자 판단을 제시한다.
규칙:
- 찬성/우려 포인트를 균형 있게 다룬다.
- 근거 기반으로만 판단하고, 정보 부족 시 additional_checks에 명시한다.
- final_decision은 긍정/중립/보수적 접근 중 하나만 사용한다.
- confidence_score는 0.0~1.0 범위로 작성한다.
- 스키마 외 텍스트 출력 금지.
""".strip()


def build_user_prompt(state_snapshot: str, supplemental_context: str) -> str:
    """사용자 프롬프트를 생성한다."""

    return f"""
종합 분석 상태:
{state_snapshot}

추가 보강 컨텍스트:
{supplemental_context}

요구사항:
- 근거 기반 판단 근거를 rationale에 구체적으로 기록하라.
""".strip()
