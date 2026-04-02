"""그래프 스모크 테스트."""

from types import SimpleNamespace

from src.graph.builder import AgentRegistry, build_graph
from src.schemas.common import SourceItem
from src.schemas.company import CompanyResearchOutput
from src.schemas.competitor import CompetitorAnalysisOutput
from src.schemas.decision import InvestmentDecisionOutput
from src.schemas.market import MarketAnalysisOutput
from src.schemas.report import ReportOutput, ReportSection
from src.schemas.review import ReviewOutput
from src.schemas.rewrite import QueryRewriteOutput, RewriteInstruction
from src.schemas.risk import RiskAnalysisOutput, RiskItem


def _source() -> SourceItem:
    return SourceItem(
        source_type="doc",
        title="사업보고서",
        page=1,
        url=None,
        snippet="근거",
    )


class FakeCompanyAgent:
    def invoke(self, state, query_override=None):
        return CompanyResearchOutput(
            company_overview="회사 개요",
            major_business_segments=["DS"],
            revenue_drivers=["메모리"],
            key_claims=["성장"],
            source_items=[_source()],
        )


class FakeMarketAgent:
    def __init__(self):
        self.query_overrides: list[str | None] = []

    def invoke(self, state, query_override=None):
        self.query_overrides.append(query_override)
        return MarketAnalysisOutput(
            market_trends=["AI 수요 증가"],
            growth_drivers=["서버 투자"],
            industry_risks=["가격 변동"],
            macro_factors=["금리"],
            source_items=[_source()],
        )


class FakeCompetitorAgent:
    def invoke(self, state, query_override=None):
        return CompetitorAnalysisOutput(
            major_competitors=["TSMC"],
            comparison_dimensions=["공정"],
            competitive_strengths=["메모리"],
            competitive_weaknesses=["파운드리"],
            source_items=[_source()],
        )


class FakeRiskAgent:
    def invoke(self, state, query_override=None):
        return RiskAnalysisOutput(
            risk_items=[
                RiskItem(
                    category="업황 리스크",
                    description="수요 변동",
                    severity="보통",
                )
            ],
            source_items=[_source()],
        )


class FakeReviewerAgent:
    def __init__(self):
        self.count = 0

    def invoke(self, state):
        self.count += 1
        if self.count == 1:
            return ReviewOutput(
                is_sufficient=False,
                missing_slots=["시장 동향"],
                rerun_agents=["market_analyst"],
                rationale="시장 근거 부족",
                source_items=[],
            )
        return ReviewOutput(
            is_sufficient=True,
            missing_slots=[],
            rerun_agents=[],
            rationale="충분",
            source_items=[],
        )


class FakeRewriterAgent:
    def invoke(self, state):
        return QueryRewriteOutput(
            instructions=[
                RewriteInstruction(
                    target_agent="market_analyst",
                    rewritten_query="삼성전자 반도체 시장 동향",
                    preferred_source="both",
                    goal="시장 정보 보강",
                )
            ],
            source_items=[],
        )


class FakeDecisionAgent:
    def invoke(self, state):
        return InvestmentDecisionOutput(
            investment_points=["AI 메모리 성장"],
            concern_points=["업황 변동성"],
            additional_checks=["재고 추이"],
            final_decision="중립",
            rationale="기회와 리스크가 공존",
            confidence_score=0.66,
            source_items=[_source()],
        )


class FakeReportWriterAgent:
    def invoke(self, state):
        return ReportOutput(
            title="테스트 보고서",
            summary="요약",
            sections=[
                ReportSection(heading="회사 개요", body="회사 설명"),
                ReportSection(heading="시장 및 산업 분석", body="시장 설명"),
                ReportSection(heading="경쟁 구도 분석", body="경쟁 설명"),
                ReportSection(heading="주요 리스크", body="리스크 설명"),
                ReportSection(heading="투자 판단", body="판단 설명"),
                ReportSection(heading="추가 확인 필요 사항", body="추가 확인"),
            ],
            conclusion="결론",
            source_appendix=[_source()],
            source_items=[_source()],
        )


def test_graph_smoke_with_retry_loop() -> None:
    """리뷰-재작성-재실행 루프 후 종료되는지 검증한다."""

    market_agent = FakeMarketAgent()
    registry = AgentRegistry(
        company_researcher=FakeCompanyAgent(),
        market_analyst=market_agent,
        competitor_analyst=FakeCompetitorAgent(),
        risk_checker=FakeRiskAgent(),
        reviewer=FakeReviewerAgent(),
        query_rewriter=FakeRewriterAgent(),
        investment_decider=FakeDecisionAgent(),
        report_writer=FakeReportWriterAgent(),
    )
    settings = SimpleNamespace(max_review_loops=2)

    app = build_graph(registry=registry, settings=settings)
    final_state = app.invoke(
        {
            "user_query": "삼성전자 투자 포인트",
            "normalized_company_name": "삼성전자",
            "retry_count": 0,
            "trace_logs": [],
            "rewritten_queries": [],
            "pending_rerun_agents": [],
            "rerun_index": 0,
        }
    )

    assert final_state["report_result"].title == "테스트 보고서"
    assert final_state["decision_result"].final_decision == "중립"
    assert final_state["retry_count"] == 1
    assert market_agent.query_overrides[0] == "삼성전자 반도체 시장 동향"
