"""그래프 라우팅 모듈."""

from __future__ import annotations

from src.graph.state import GraphState


def route_after_review(state: GraphState, max_review_loops: int) -> str:
    """리뷰 결과에 따라 다음 노드를 결정한다."""

    review_result = state.get("review_result")
    if review_result is None:
        return "query_rewriter"

    if review_result.is_sufficient:
        return "decision"

    retry_count = state.get("retry_count", 0)
    if retry_count >= max_review_loops:
        return "forced_decision"

    return "query_rewriter"


def route_rerun_dispatch(state: GraphState) -> str:
    """재실행 큐를 순차 라우팅한다."""

    pending = state.get("pending_rerun_agents", [])
    rerun_index = state.get("rerun_index", 0)

    if rerun_index >= len(pending):
        return "review"

    agent_name = pending[rerun_index]
    mapping = {
        "company_researcher": "company",
        "market_analyst": "market",
        "competitor_analyst": "competitor",
        "risk_checker": "risk",
    }
    return mapping.get(agent_name, "review")
