"""LangGraph 빌더 모듈."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langgraph.graph import END, START, StateGraph

from src.agents.company_researcher import CompanyResearcherAgent
from src.agents.competitor_analyst import CompetitorAnalystAgent
from src.agents.investment_decider import InvestmentDeciderAgent
from src.agents.market_analyst import MarketAnalystAgent
from src.agents.query_rewriter import QueryRewriterAgent
from src.agents.report_writer import ReportWriterAgent
from src.agents.reviewer import ReviewerAgent
from src.agents.risk_checker import RiskCheckerAgent
from src.graph.routing import route_after_review, route_rerun_dispatch
from src.graph.state import GraphState
from src.settings import Settings


@dataclass
class AgentRegistry:
    """그래프에서 사용하는 에이전트 집합."""

    company_researcher: CompanyResearcherAgent
    market_analyst: MarketAnalystAgent
    competitor_analyst: CompetitorAnalystAgent
    risk_checker: RiskCheckerAgent
    reviewer: ReviewerAgent
    query_rewriter: QueryRewriterAgent
    investment_decider: InvestmentDeciderAgent
    report_writer: ReportWriterAgent


def _normalize_agent_name(name: str) -> str:
    """재실행 대상 에이전트 이름을 표준화한다."""

    lowered = name.strip().lower()
    mapping = {
        "회사 리서처": "company_researcher",
        "company": "company_researcher",
        "company_researcher": "company_researcher",
        "마켓 분석가": "market_analyst",
        "market": "market_analyst",
        "market_analyst": "market_analyst",
        "경쟁사 분석가": "competitor_analyst",
        "competitor": "competitor_analyst",
        "competitor_analyst": "competitor_analyst",
        "위험 확인": "risk_checker",
        "risk": "risk_checker",
        "risk_checker": "risk_checker",
    }
    return mapping.get(name, mapping.get(lowered, lowered))


def _find_rewritten_query(state: GraphState, target_agent: str) -> str | None:
    """대상 에이전트용 재작성 질의를 조회한다."""

    normalized_target = _normalize_agent_name(target_agent)
    for instruction in state.get("rewritten_queries", []):
        if _normalize_agent_name(instruction.target_agent) == normalized_target:
            return instruction.rewritten_query
    return None


def _append_trace(state: GraphState, message: str) -> list[str]:
    """trace 로그를 누적한다."""

    current = list(state.get("trace_logs", []))
    current.append(message)
    return current


def _pop_agent_execution_log(agent: object) -> dict[str, Any] | None:
    """에이전트에서 최근 실행 로그를 꺼낸다."""

    pop_method = getattr(agent, "pop_execution_log", None)
    if callable(pop_method):
        return pop_method()
    return None


def _append_debug_log(state: GraphState, execution_log: dict[str, Any] | None) -> list[dict[str, Any]]:
    """구조화 디버그 로그를 누적한다."""

    current = list(state.get("debug_logs", []))
    if execution_log is not None:
        current.append(execution_log)
    return current


def build_graph(registry: AgentRegistry, settings: Settings):
    """LangGraph 워크플로우를 생성한다."""

    graph = StateGraph(GraphState)

    def initial_query_rewriter_node(state: GraphState) -> GraphState:
        rewrite_output = registry.query_rewriter.invoke(state)
        execution_log = _pop_agent_execution_log(registry.query_rewriter)
        return {
            "rewritten_queries": rewrite_output.instructions,
            "trace_logs": _append_trace(
                state,
                "초기 쿼리 재작성 완료",
            ),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def company_node(state: GraphState) -> GraphState:
        output = registry.company_researcher.invoke(
            state,
            query_override=_find_rewritten_query(state, "company_researcher"),
        )
        execution_log = _pop_agent_execution_log(registry.company_researcher)
        return {
            "company_research": output,
            "trace_logs": _append_trace(state, "회사 리서처 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def market_node(state: GraphState) -> GraphState:
        output = registry.market_analyst.invoke(
            state,
            query_override=_find_rewritten_query(state, "market_analyst"),
        )
        execution_log = _pop_agent_execution_log(registry.market_analyst)
        return {
            "market_analysis": output,
            "trace_logs": _append_trace(state, "마켓 분석가 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def competitor_node(state: GraphState) -> GraphState:
        output = registry.competitor_analyst.invoke(
            state,
            query_override=_find_rewritten_query(state, "competitor_analyst"),
        )
        execution_log = _pop_agent_execution_log(registry.competitor_analyst)
        return {
            "competitor_analysis": output,
            "trace_logs": _append_trace(state, "경쟁사 분석가 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def risk_node(state: GraphState) -> GraphState:
        output = registry.risk_checker.invoke(
            state,
            query_override=_find_rewritten_query(state, "risk_checker"),
        )
        execution_log = _pop_agent_execution_log(registry.risk_checker)
        return {
            "risk_analysis": output,
            "trace_logs": _append_trace(state, "위험 확인 에이전트 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def review_node(state: GraphState) -> GraphState:
        output = registry.reviewer.invoke(state)
        execution_log = _pop_agent_execution_log(registry.reviewer)
        return {
            "review_result": output,
            "trace_logs": _append_trace(
                state,
                f"리뷰 완료 (충분성={output.is_sufficient})",
            ),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def query_rewriter_node(state: GraphState) -> GraphState:
        rewrite_output = registry.query_rewriter.invoke(state)
        execution_log = _pop_agent_execution_log(registry.query_rewriter)
        pending = [
            _normalize_agent_name(item.target_agent)
            for item in rewrite_output.instructions
            if _normalize_agent_name(item.target_agent)
            in {"company_researcher", "market_analyst", "competitor_analyst", "risk_checker"}
        ]
        return {
            "rewritten_queries": rewrite_output.instructions,
            "pending_rerun_agents": pending,
            "rerun_index": 0,
            "retry_count": state.get("retry_count", 0) + 1,
            "trace_logs": _append_trace(
                state,
                f"쿼리 재작성 완료 (재실행 대상={pending})",
            ),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def rerun_dispatch_node(state: GraphState) -> GraphState:
        return {
            "trace_logs": _append_trace(state, "재실행 라우팅 확인"),
        }

    def rerun_company_node(state: GraphState) -> GraphState:
        output = registry.company_researcher.invoke(
            state,
            query_override=_find_rewritten_query(state, "company_researcher"),
        )
        execution_log = _pop_agent_execution_log(registry.company_researcher)
        return {
            "company_research": output,
            "rerun_index": state.get("rerun_index", 0) + 1,
            "trace_logs": _append_trace(state, "회사 리서처 재실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def rerun_market_node(state: GraphState) -> GraphState:
        output = registry.market_analyst.invoke(
            state,
            query_override=_find_rewritten_query(state, "market_analyst"),
        )
        execution_log = _pop_agent_execution_log(registry.market_analyst)
        return {
            "market_analysis": output,
            "rerun_index": state.get("rerun_index", 0) + 1,
            "trace_logs": _append_trace(state, "마켓 분석가 재실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def rerun_competitor_node(state: GraphState) -> GraphState:
        output = registry.competitor_analyst.invoke(
            state,
            query_override=_find_rewritten_query(state, "competitor_analyst"),
        )
        execution_log = _pop_agent_execution_log(registry.competitor_analyst)
        return {
            "competitor_analysis": output,
            "rerun_index": state.get("rerun_index", 0) + 1,
            "trace_logs": _append_trace(state, "경쟁사 분석가 재실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def rerun_risk_node(state: GraphState) -> GraphState:
        output = registry.risk_checker.invoke(
            state,
            query_override=_find_rewritten_query(state, "risk_checker"),
        )
        execution_log = _pop_agent_execution_log(registry.risk_checker)
        return {
            "risk_analysis": output,
            "rerun_index": state.get("rerun_index", 0) + 1,
            "trace_logs": _append_trace(state, "위험 확인 에이전트 재실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def forced_decision_node(state: GraphState) -> GraphState:
        warning = (
            "최대 리뷰 루프 수를 초과하여 불충분 상태에서 투자 판단 단계로 강제 진행합니다."
        )
        return {
            "insufficient_warning": warning,
            "trace_logs": _append_trace(state, warning),
        }

    def decision_node(state: GraphState) -> GraphState:
        output = registry.investment_decider.invoke(state)
        execution_log = _pop_agent_execution_log(registry.investment_decider)
        return {
            "decision_result": output,
            "trace_logs": _append_trace(state, "투자 판단 에이전트 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    def report_node(state: GraphState) -> GraphState:
        output = registry.report_writer.invoke(state)
        execution_log = _pop_agent_execution_log(registry.report_writer)
        return {
            "report_result": output,
            "trace_logs": _append_trace(state, "투자 보고서 작성 에이전트 실행 완료"),
            "debug_logs": _append_debug_log(state, execution_log),
        }

    graph.add_node("initial_query_rewriter", initial_query_rewriter_node)
    graph.add_node("company", company_node)
    graph.add_node("market", market_node)
    graph.add_node("competitor", competitor_node)
    graph.add_node("risk", risk_node)
    graph.add_node("review", review_node)
    graph.add_node("query_rewriter", query_rewriter_node)
    graph.add_node("rerun_dispatch", rerun_dispatch_node)
    graph.add_node("rerun_company", rerun_company_node)
    graph.add_node("rerun_market", rerun_market_node)
    graph.add_node("rerun_competitor", rerun_competitor_node)
    graph.add_node("rerun_risk", rerun_risk_node)
    graph.add_node("forced_decision", forced_decision_node)
    graph.add_node("decision", decision_node)
    graph.add_node("report", report_node)

    graph.add_edge(START, "initial_query_rewriter")
    graph.add_edge("initial_query_rewriter", "company")
    graph.add_edge("company", "market")
    graph.add_edge("market", "competitor")
    graph.add_edge("competitor", "risk")
    graph.add_edge("risk", "review")

    graph.add_conditional_edges(
        "review",
        lambda state: route_after_review(state, settings.max_review_loops),
        {
            "decision": "decision",
            "query_rewriter": "query_rewriter",
            "forced_decision": "forced_decision",
        },
    )

    graph.add_edge("query_rewriter", "rerun_dispatch")
    graph.add_conditional_edges(
        "rerun_dispatch",
        route_rerun_dispatch,
        {
            "company": "rerun_company",
            "market": "rerun_market",
            "competitor": "rerun_competitor",
            "risk": "rerun_risk",
            "review": "review",
        },
    )

    graph.add_edge("rerun_company", "rerun_dispatch")
    graph.add_edge("rerun_market", "rerun_dispatch")
    graph.add_edge("rerun_competitor", "rerun_dispatch")
    graph.add_edge("rerun_risk", "rerun_dispatch")

    graph.add_edge("forced_decision", "decision")
    graph.add_edge("decision", "report")
    graph.add_edge("report", END)

    return graph.compile()
