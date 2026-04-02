"""스키마 검증 테스트."""

import pytest
from pydantic import ValidationError

from src.schemas.common import SourceItem
from src.schemas.company import CompanyResearchOutput
from src.schemas.report import ReportSection
from src.schemas.review import ReviewOutput
from src.schemas.rewrite import QueryRewriteOutput, RewriteInstruction
from src.schemas.state import GraphStateModel


def test_company_schema_validation() -> None:
    """회사 스키마가 필수 필드를 검증하는지 확인한다."""

    source = SourceItem(
        source_type="doc",
        title="사업보고서",
        page=12,
        url=None,
        snippet="핵심 사업 설명",
    )
    output = CompanyResearchOutput(
        company_overview="회사 개요",
        major_business_segments=["DX", "DS"],
        revenue_drivers=["메모리 수요"],
        key_claims=["AI 반도체 강화"],
        source_items=[source],
    )

    assert output.company_overview == "회사 개요"
    assert output.source_items[0].source_type == "doc"


def test_review_and_rewrite_schema() -> None:
    """리뷰/재작성 스키마의 필수 필드를 확인한다."""

    review = ReviewOutput(
        is_sufficient=False,
        missing_slots=["시장 동향"],
        rerun_agents=["market_analyst"],
        rationale="시장 근거가 부족함",
        source_items=[],
    )
    rewrite = QueryRewriteOutput(
        instructions=[
            RewriteInstruction(
                target_agent="market_analyst",
                rewritten_query="삼성전자 반도체 시장 동향",
                preferred_source="both",
                goal="시장 근거 보강",
            )
        ],
        source_items=[],
    )

    assert review.is_sufficient is False
    assert rewrite.instructions[0].preferred_source == "both"


def test_graph_state_has_debug_logs_default() -> None:
    """그래프 상태 스키마가 debug_logs 기본값을 제공하는지 확인한다."""

    state = GraphStateModel(
        user_query="테스트 질의",
        normalized_company_name="삼성전자",
    )
    assert state.debug_logs == []


def test_report_section_heading_literal_validation() -> None:
    """보고서 섹션 heading이 허용 목록만 받는지 확인한다."""

    ReportSection(heading="회사 개요", body="본문")

    with pytest.raises(ValidationError):
        ReportSection(heading="1. 회사 개요", body="본문")
