"""LangGraph 상태 타입 정의."""

from __future__ import annotations

from typing import Any, TypedDict

from src.schemas.company import CompanyResearchOutput
from src.schemas.competitor import CompetitorAnalysisOutput
from src.schemas.decision import InvestmentDecisionOutput
from src.schemas.market import MarketAnalysisOutput
from src.schemas.report import ReportOutput
from src.schemas.review import ReviewOutput
from src.schemas.rewrite import RewriteInstruction
from src.schemas.risk import RiskAnalysisOutput


class GraphState(TypedDict, total=False):
    """워크플로우 상태."""

    user_query: str
    normalized_company_name: str
    company_research: CompanyResearchOutput | None
    market_analysis: MarketAnalysisOutput | None
    competitor_analysis: CompetitorAnalysisOutput | None
    risk_analysis: RiskAnalysisOutput | None
    review_result: ReviewOutput | None
    rewritten_queries: list[RewriteInstruction]
    decision_result: InvestmentDecisionOutput | None
    report_result: ReportOutput | None
    retry_count: int
    trace_logs: list[str]
    debug_logs: list[dict[str, Any]]
    pending_rerun_agents: list[str]
    rerun_index: int
    insufficient_warning: str | None
