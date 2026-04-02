"""쿼리 재작성 에이전트."""

from __future__ import annotations

from typing import Iterable

from src.agents.base import BaseStructuredAgent
from src.graph.state import GraphState
from src.prompts.query_rewriter import SYSTEM_PROMPT, build_user_prompt
from src.schemas.rewrite import QueryRewriteOutput, RewriteInstruction


ALL_TARGET_AGENTS = [
    "company_researcher",
    "market_analyst",
    "competitor_analyst",
    "risk_checker",
]
INITIAL_MISSING_SLOTS = [
    "회사 개요/사업 구조",
    "시장/산업 동향",
    "경쟁 구도",
    "투자 리스크",
]


class QueryRewriterAgent(BaseStructuredAgent[QueryRewriteOutput]):
    """부족 슬롯 보완용 쿼리 재작성 에이전트."""

    def __init__(self, model, retrieval_top_k: int = 5):
        super().__init__(
            model=model,
            retrieval_top_k=retrieval_top_k,
            agent_name="query_rewriter",
        )

    @staticmethod
    def _normalize_target_agent(target_agent: str) -> str:
        """에이전트 이름을 표준 키로 정규화한다."""

        mapping = {
            "company": "company_researcher",
            "company_researcher": "company_researcher",
            "market": "market_analyst",
            "market_analyst": "market_analyst",
            "competitor": "competitor_analyst",
            "competitor_analyst": "competitor_analyst",
            "risk": "risk_checker",
            "risk_checker": "risk_checker",
            "회사 리서처": "company_researcher",
            "마켓 분석가": "market_analyst",
            "경쟁사 분석가": "competitor_analyst",
            "위험 확인": "risk_checker",
        }
        lowered = target_agent.strip().lower()
        return mapping.get(target_agent, mapping.get(lowered, lowered))

    @staticmethod
    def _unique_normalized_agents(target_agents: Iterable[str]) -> list[str]:
        """중복을 제거한 정규화 에이전트 목록을 반환한다."""

        unique_agents: list[str] = []
        for item in target_agents:
            normalized = QueryRewriterAgent._normalize_target_agent(item)
            if normalized not in unique_agents:
                unique_agents.append(normalized)
        return unique_agents

    def _default_instruction(self, state: GraphState, target_agent: str) -> RewriteInstruction:
        """기본 재작성 지시를 생성한다."""

        role_map = {
            "company_researcher": (
                "회사 사업 구조 매출 동인 핵심 제품",
                "doc",
                "회사 사업/매출 기반 정보를 보강한다.",
            ),
            "market_analyst": (
                "시장 규모 성장률 산업 동향 수요 사이클",
                "both",
                "시장/산업 근거를 보강한다.",
            ),
            "competitor_analyst": (
                "주요 경쟁사 점유율 기술 비교 포지셔닝",
                "both",
                "경쟁 구도 근거를 보강한다.",
            ),
            "risk_checker": (
                "리스크 규제 지정학 업황 변동성",
                "both",
                "핵심 리스크 근거를 보강한다.",
            ),
        }
        keywords, preferred_source, goal = role_map.get(
            target_agent,
            ("핵심 근거", "both", "누락된 정보를 보강한다."),
        )
        rewritten_query = f"{state['normalized_company_name']} {state['user_query']} {keywords}"
        return RewriteInstruction(
            target_agent=target_agent,
            rewritten_query=rewritten_query.strip(),
            preferred_source=preferred_source,
            goal=goal,
        )

    def _ensure_required_instructions(
        self,
        state: GraphState,
        required_agents: list[str],
        instructions: list[RewriteInstruction],
    ) -> list[RewriteInstruction]:
        """필수 에이전트별 재작성 지시를 보장한다."""

        existing: dict[str, RewriteInstruction] = {}
        for item in instructions:
            normalized = self._normalize_target_agent(item.target_agent)
            item.target_agent = normalized
            if normalized not in existing:
                existing[normalized] = item

        normalized_required = self._unique_normalized_agents(required_agents)
        final_instructions: list[RewriteInstruction] = []
        for agent in normalized_required:
            final_instructions.append(existing.get(agent, self._default_instruction(state, agent)))
        return final_instructions

    def invoke(self, state: GraphState) -> QueryRewriteOutput:
        """초기/재실행 대상 에이전트별 검색 질의를 생성한다."""

        execution_log = self._start_execution_log(
            state=state,
            query=state["user_query"],
            query_override=None,
        )
        review_result = state.get("review_result")
        stage = "initial_decomposition" if review_result is None else "review_retry"
        if review_result is None:
            missing_slots = INITIAL_MISSING_SLOTS
            target_agents = ALL_TARGET_AGENTS
        else:
            missing_slots = review_result.missing_slots
            target_agents = review_result.rerun_agents

        execution_log["input"]["stage"] = stage
        execution_log["input"]["missing_slots"] = missing_slots
        execution_log["input"]["target_agents"] = target_agents

        normalized_targets = self._unique_normalized_agents(target_agents)
        if not normalized_targets:
            output = QueryRewriteOutput(instructions=[])
            self._finalize_execution_log(execution_log, output)
            return output

        output = self._invoke_model(
            output_model=QueryRewriteOutput,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_user_prompt(
                user_query=state["user_query"],
                missing_slots=missing_slots,
                rerun_agents=normalized_targets,
                stage=stage,
            ),
        )
        output.instructions = self._ensure_required_instructions(
            state=state,
            required_agents=normalized_targets,
            instructions=output.instructions,
        )
        self._finalize_execution_log(execution_log, output)
        return output
