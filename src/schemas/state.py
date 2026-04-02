"""상태 스키마 정의."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from src.schemas.company import CompanyResearchOutput
from src.schemas.competitor import CompetitorAnalysisOutput
from src.schemas.decision import InvestmentDecisionOutput
from src.schemas.market import MarketAnalysisOutput
from src.schemas.report import ReportOutput
from src.schemas.review import ReviewOutput
from src.schemas.rewrite import RewriteInstruction
from src.schemas.risk import RiskAnalysisOutput


class GraphStateModel(BaseModel):
    """그래프 상태 직렬화를 위한 Pydantic 모델."""

    user_query: str
    normalized_company_name: str
    company_research: CompanyResearchOutput | None = None
    market_analysis: MarketAnalysisOutput | None = None
    competitor_analysis: CompetitorAnalysisOutput | None = None
    risk_analysis: RiskAnalysisOutput | None = None
    review_result: ReviewOutput | None = None
    rewritten_queries: list[RewriteInstruction] = Field(default_factory=list)
    decision_result: InvestmentDecisionOutput | None = None
    report_result: ReportOutput | None = None
    retry_count: int = 0
    trace_logs: list[str] = Field(default_factory=list)
    debug_logs: list[dict[str, Any]] = Field(default_factory=list)
    pending_rerun_agents: list[str] = Field(default_factory=list)
    rerun_index: int = 0
    insufficient_warning: str | None = None
