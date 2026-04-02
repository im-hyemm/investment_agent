"""CLI 엔트리포인트."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.agents.company_researcher import CompanyResearcherAgent
from src.agents.competitor_analyst import CompetitorAnalystAgent
from src.agents.investment_decider import InvestmentDeciderAgent
from src.agents.market_analyst import MarketAnalystAgent
from src.agents.query_rewriter import QueryRewriterAgent
from src.agents.report_writer import ReportWriterAgent
from src.agents.reviewer import ReviewerAgent
from src.agents.risk_checker import RiskCheckerAgent
from src.graph.builder import AgentRegistry, build_graph
from src.graph.state import GraphState
from src.logging_config import setup_logging
from src.retrieval.embeddings import get_embeddings
from src.retrieval.ingest import ensure_index
from src.retrieval.vector_store import FaissVectorStore
from src.schemas.state import GraphStateModel
from src.services.file_io import write_json, write_text
from src.services.llm_factory import create_chat_model
from src.services.report_renderer import render_report_markdown
from src.settings import get_settings
from src.tools.doc_search import set_default_vector_store
from src.utils.slug import slugify
from src.utils.text import normalize_company_name
from src.utils.time_utils import now_compact


LOGGER = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """CLI 인자를 파싱한다.

    Returns:
        argparse.Namespace: 파싱 결과.
    """

    parser = argparse.ArgumentParser(
        description="LangGraph 기반 멀티에이전트 투자 리서치 CLI",
    )
    parser.add_argument("--query", required=True, help="투자 질의")
    parser.add_argument(
        "--pdf-path",
        default="data/raw/samsung_report.pdf",
        help="분석 대상 PDF 경로",
    )
    parser.add_argument(
        "--rebuild-index",
        action="store_true",
        help="인덱스를 강제로 재생성",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="디버그 로그 활성화",
    )
    return parser.parse_args()


def build_registry(
    settings,
    vector_store: FaissVectorStore,
):
    """에이전트 레지스트리를 구성한다."""

    model = create_chat_model(settings)
    return AgentRegistry(
        company_researcher=CompanyResearcherAgent(
            model=model,
            vector_store=vector_store,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        market_analyst=MarketAnalystAgent(
            model=model,
            vector_store=vector_store,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        competitor_analyst=CompetitorAnalystAgent(
            model=model,
            vector_store=vector_store,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        risk_checker=RiskCheckerAgent(
            model=model,
            vector_store=vector_store,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        reviewer=ReviewerAgent(
            model=model,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        query_rewriter=QueryRewriterAgent(
            model=model,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        investment_decider=InvestmentDeciderAgent(
            model=model,
            vector_store=vector_store,
            retrieval_top_k=settings.retrieval_top_k,
        ),
        report_writer=ReportWriterAgent(
            model=model,
            retrieval_top_k=settings.retrieval_top_k,
        ),
    )


def run() -> int:
    """CLI 실행 함수.

    Returns:
        int: 종료 코드.
    """

    args = parse_args()
    run_timestamp = now_compact()
    log_path = Path("logs") / f"run_{run_timestamp}.log"
    setup_logging(log_path=log_path, debug=args.debug)

    try:
        settings = get_settings()
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.error("설정 로드 실패: %s", exc)
        return 1

    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        LOGGER.error("PDF 파일을 찾을 수 없습니다: %s", pdf_path)
        return 1

    try:
        ensure_index(settings=settings, pdf_path=pdf_path, rebuild_index=args.rebuild_index)
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.exception("인덱스 준비 실패: %s", exc)
        return 1

    try:
        embeddings = get_embeddings(settings)
        vector_store = FaissVectorStore(
            index_dir=settings.index_dir,
            embeddings=embeddings,
            search_mode=settings.search_mode,
            hybrid_fetch_k_multiplier=settings.hybrid_fetch_k_multiplier,
            hybrid_rrf_k=settings.hybrid_rrf_k,
            hybrid_vector_weight=settings.hybrid_vector_weight,
            hybrid_keyword_weight=settings.hybrid_keyword_weight,
            bm25_k1=settings.bm25_k1,
            bm25_b=settings.bm25_b,
        )
        vector_store.load()
        set_default_vector_store(vector_store)

        registry = build_registry(settings=settings, vector_store=vector_store)
        app = build_graph(registry=registry, settings=settings)

        initial_state: GraphState = {
            "user_query": args.query,
            "normalized_company_name": normalize_company_name(args.query),
            "company_research": None,
            "market_analysis": None,
            "competitor_analysis": None,
            "risk_analysis": None,
            "review_result": None,
            "rewritten_queries": [],
            "decision_result": None,
            "report_result": None,
            "retry_count": 0,
            "trace_logs": [],
            "debug_logs": [],
            "pending_rerun_agents": [],
            "rerun_index": 0,
            "insufficient_warning": None,
        }

        final_state = app.invoke(initial_state)
        validated_state = GraphStateModel.model_validate(final_state)

        if validated_state.report_result is None:
            LOGGER.error("보고서 생성에 실패했습니다.")
            return 1

        report_markdown = render_report_markdown(validated_state.report_result)
        slug = slugify(args.query)
        md_path = Path("reports") / f"{run_timestamp}_{slug}.md"
        json_path = Path("reports") / f"{run_timestamp}_{slug}.json"

        write_text(md_path, report_markdown)
        write_json(json_path, validated_state)

        LOGGER.info("실행 완료")
        LOGGER.info("Markdown 보고서: %s", md_path)
        LOGGER.info("Structured JSON: %s", json_path)
        LOGGER.info("로그 파일: %s", log_path)
        return 0
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.exception("워크플로우 실행 실패: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(run())
