"""투자 보고서 작성 에이전트."""

from __future__ import annotations

from src.agents.base import BaseStructuredAgent
from src.graph.state import GraphState
from src.prompts.report_writer import SYSTEM_PROMPT, build_user_prompt
from src.schemas.report import ReportOutput


class ReportWriterAgent(BaseStructuredAgent[ReportOutput]):
    """최종 structured 데이터를 보고서 형태로 재구성한다."""

    def __init__(self, model, retrieval_top_k: int = 5):
        super().__init__(
            model=model,
            retrieval_top_k=retrieval_top_k,
            agent_name="report_writer",
        )

    def invoke(self, state: GraphState) -> ReportOutput:
        """보고서 structured 출력 생성."""

        execution_log = self._start_execution_log(
            state=state,
            query=state["user_query"],
            query_override=None,
        )
        snapshot = self._state_to_json(
            {
                "user_query": state.get("user_query"),
                "normalized_company_name": state.get("normalized_company_name"),
                "company_research": state.get("company_research"),
                "market_analysis": state.get("market_analysis"),
                "competitor_analysis": state.get("competitor_analysis"),
                "risk_analysis": state.get("risk_analysis"),
                "decision_result": state.get("decision_result"),
                "insufficient_warning": state.get("insufficient_warning"),
            }
        )
        execution_log["input"]["snapshot_preview"] = self._compact_text(snapshot, max_length=500)
        output = self._invoke_model(
            output_model=ReportOutput,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_user_prompt(snapshot),
        )

        if not output.source_appendix:
            collected = []
            for key in ["company_research", "market_analysis", "competitor_analysis", "risk_analysis", "decision_result"]:
                item = state.get(key)
                if item is not None and getattr(item, "source_items", None):
                    collected.extend(item.source_items)
            output.source_appendix = collected

        if not output.source_items:
            output.source_items = output.source_appendix
        self._finalize_execution_log(execution_log, output)
        return output
