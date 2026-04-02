"""투자 판단 에이전트."""

from __future__ import annotations

from src.agents.base import BaseStructuredAgent
from src.graph.state import GraphState
from src.prompts.investment_decider import SYSTEM_PROMPT, build_user_prompt
from src.retrieval.vector_store import FaissVectorStore
from src.schemas.decision import InvestmentDecisionOutput
from src.tools.doc_search import doc_search
from src.tools.web_search import web_search


class InvestmentDeciderAgent(BaseStructuredAgent[InvestmentDecisionOutput]):
    """최종 투자 판단 에이전트."""

    def __init__(self, model, vector_store: FaissVectorStore, retrieval_top_k: int = 5):
        super().__init__(
            model=model,
            retrieval_top_k=retrieval_top_k,
            agent_name="investment_decider",
        )
        self.vector_store = vector_store

    def _current_source_count(self, state: GraphState) -> int:
        """누적 출처 개수를 계산한다."""

        total = 0
        for key in ["company_research", "market_analysis", "competitor_analysis", "risk_analysis"]:
            item = state.get(key)
            if item is not None and getattr(item, "source_items", None):
                total += len(item.source_items)
        return total

    def invoke(self, state: GraphState) -> InvestmentDecisionOutput:
        """최종 투자 판단을 생성한다."""

        execution_log = self._start_execution_log(
            state=state,
            query=state["user_query"],
            query_override=None,
        )
        supplemental_doc: list[dict] = []
        supplemental_web: list[dict] = []
        current_source_count = self._current_source_count(state)
        requires_supplemental = current_source_count < 6 or state.get("insufficient_warning") is not None
        execution_log["input"]["current_source_count"] = current_source_count
        execution_log["input"]["requires_supplemental_search"] = requires_supplemental

        # 증거가 빈약한 경우에만 추가 보강 검색
        if requires_supplemental:
            doc_query = f"{state['normalized_company_name']} 투자 포인트 리스크 {state['user_query']}"
            supplemental_doc = doc_search(
                query=doc_query,
                top_k=self.retrieval_top_k,
                chunk_type="text",
                store=self.vector_store,
            )
            self._record_doc_tool_call(
                execution_log,
                query=doc_query,
                top_k=self.retrieval_top_k,
                chunk_type="text",
                filters=None,
                results=supplemental_doc,
            )
            web_query = f"{state['normalized_company_name']} 투자 포인트 리스크"
            supplemental_web = web_search(
                query=web_query,
                top_k=self.retrieval_top_k,
            )
            self._record_web_tool_call(
                execution_log,
                query=web_query,
                top_k=self.retrieval_top_k,
                results=supplemental_web,
            )

        snapshot = self._state_to_json(
            {
                "company_research": state.get("company_research"),
                "market_analysis": state.get("market_analysis"),
                "competitor_analysis": state.get("competitor_analysis"),
                "risk_analysis": state.get("risk_analysis"),
                "review_result": state.get("review_result"),
                "insufficient_warning": state.get("insufficient_warning"),
            }
        )
        supplemental_context = "\n\n".join(
            [
                self._format_doc_context(supplemental_doc),
                self._format_web_context(supplemental_web),
            ]
        )

        output = self._invoke_model(
            output_model=InvestmentDecisionOutput,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_user_prompt(snapshot, supplemental_context),
        )

        if not output.source_items:
            output.source_items = self._source_items_from_doc(supplemental_doc) + self._source_items_from_web(
                supplemental_web
            )
        self._finalize_execution_log(execution_log, output)
        return output
