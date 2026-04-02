"""마켓 분석가 에이전트."""

from __future__ import annotations

from src.agents.base import BaseStructuredAgent
from src.graph.state import GraphState
from src.prompts.market_analyst import SYSTEM_PROMPT, build_user_prompt
from src.retrieval.vector_store import FaissVectorStore
from src.schemas.market import MarketAnalysisOutput
from src.tools.doc_search import doc_search
from src.tools.web_search import web_search


class MarketAnalystAgent(BaseStructuredAgent[MarketAnalysisOutput]):
    """시장/산업 분석 에이전트."""

    def __init__(self, model, vector_store: FaissVectorStore, retrieval_top_k: int = 5):
        super().__init__(
            model=model,
            retrieval_top_k=retrieval_top_k,
            agent_name="market_analyst",
        )
        self.vector_store = vector_store

    def invoke(self, state: GraphState, query_override: str | None = None) -> MarketAnalysisOutput:
        """시장 분석을 수행한다."""

        query = query_override or state["user_query"]
        execution_log = self._start_execution_log(state=state, query=query, query_override=query_override)
        doc_query = f"{state['normalized_company_name']} 시장 산업 동향 {query}"
        doc_results = doc_search(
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
            results=doc_results,
        )
        web_query = f"{state['normalized_company_name']} 시장 동향 산업 리스크"
        web_results = web_search(
            query=web_query,
            top_k=self.retrieval_top_k,
        )
        self._record_web_tool_call(
            execution_log,
            query=web_query,
            top_k=self.retrieval_top_k,
            results=web_results,
        )

        output = self._invoke_model(
            output_model=MarketAnalysisOutput,
            system_prompt=SYSTEM_PROMPT,
            user_prompt=build_user_prompt(
                user_query=query,
                doc_context=self._format_doc_context(doc_results),
                web_context=self._format_web_context(web_results),
            ),
        )

        if not output.source_items:
            output.source_items = self._source_items_from_doc(doc_results) + self._source_items_from_web(
                web_results
            )
        self._finalize_execution_log(execution_log, output)
        return output
