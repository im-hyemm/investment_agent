"""리뷰어 에이전트."""

from __future__ import annotations

from src.agents.base import BaseStructuredAgent
from src.graph.state import GraphState
from src.prompts.reviewer import SYSTEM_PROMPT, build_user_prompt
from src.schemas.review import ReviewOutput


class ReviewerAgent(BaseStructuredAgent[ReviewOutput]):
    """충분성 점검 에이전트."""

    def __init__(self, model, retrieval_top_k: int = 5):
        super().__init__(
            model=model,
            retrieval_top_k=retrieval_top_k,
            agent_name="reviewer",
        )

    def invoke(self, state: GraphState) -> ReviewOutput:
        """분석 결과 충분성을 평가한다."""

        execution_log = self._start_execution_log(
            state=state,
            query=state["user_query"],
            query_override=None,
        )
        state_snapshot = self._state_to_json(
            {
                "company_research": state.get("company_research"),
                "market_analysis": state.get("market_analysis"),
                "competitor_analysis": state.get("competitor_analysis"),
                "risk_analysis": state.get("risk_analysis"),
            }
        )
        execution_log["input"]["snapshot_preview"] = self._compact_text(state_snapshot, max_length=500)

        output = self._invoke_model(
            output_model=ReviewOutput,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_user_prompt(state_snapshot),
        )
        self._finalize_execution_log(execution_log, output)
        return output
