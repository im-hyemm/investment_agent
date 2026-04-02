# LangGraph 기반 CLI 멀티에이전트 투자 리서치 시스템

이 프로젝트는 단일 기업 PDF(1차 버전: 삼성전자 사업보고서)를 기반으로, 실제 투자 리서치 업무 흐름을 모사하는 LangGraph 멀티에이전트 시스템입니다.

- 입력: CLI 질의
- 처리: 회사/시장/경쟁/리스크 분석 + 리뷰/재작성 루프 + 투자 판단
- 출력:
  - `reports/{timestamp}_{slug}.md`
  - `reports/{timestamp}_{slug}.json` (`debug_logs` 포함)
  - `logs/run_{timestamp}.log`

## 핵심 특징

- LangGraph 상태 기반 워크플로우
- 모든 에이전트 출력 Pydantic structured output 강제
- 도구 최소화: `doc_search`, `web_search`
- 에이전트별 structured 디버그 로그(`input`/`tool_calls`/`rag_sources`/`output`)
- PDF 텍스트 + 표 분리 인제스트
- FAISS + BM25 하이브리드 검색(`SEARCH_MODE=hybrid`)
- UTF-8 입출력 명시

## 디렉토리 구조

```text
project_root/
  .env.example
  .gitignore
  README.md
  requirements.txt
  pyproject.toml
  data/
    raw/
      samsung_report.pdf
    processed/
      chunks.jsonl
      index/
  reports/
  logs/
  src/
    __init__.py
    main.py
    settings.py
    logging_config.py
    graph/
      __init__.py
      state.py
      builder.py
      routing.py
    agents/
      __init__.py
      base.py
      company_researcher.py
      market_analyst.py
      competitor_analyst.py
      risk_checker.py
      reviewer.py
      query_rewriter.py
      investment_decider.py
      report_writer.py
    prompts/
      __init__.py
      company_researcher.py
      market_analyst.py
      competitor_analyst.py
      risk_checker.py
      reviewer.py
      query_rewriter.py
      investment_decider.py
      report_writer.py
    schemas/
      __init__.py
      common.py
      company.py
      market.py
      competitor.py
      risk.py
      review.py
      rewrite.py
      decision.py
      report.py
      state.py
    tools/
      __init__.py
      doc_search.py
      web_search.py
    retrieval/
      __init__.py
      loaders.py
      table_parser.py
      chunkers.py
      embeddings.py
      vector_store.py
      ingest.py
    services/
      __init__.py
      llm_factory.py
      report_renderer.py
      file_io.py
    utils/
      __init__.py
      text.py
      retry.py
      time_utils.py
      slug.py
  tests/
    __init__.py
    test_schemas.py
    test_chunkers.py
    test_tools.py
    test_graph_smoke.py
```

## 설치

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

참고: BM25 키워드 토큰화는 `konlpy`의 `Okt` 명사 추출을 사용합니다. Java 런타임이 없거나 `Okt` 초기화가 실패하면 regex 토큰화로 폴백됩니다.

## 환경 변수 설정

`.env.example`를 `.env`로 복사한 뒤 값을 채우세요.

```env
OPENAI_API_KEY=...
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
VECTOR_STORE_TYPE=faiss
SEARCH_MODE=hybrid
CHUNK_SIZE_TEXT=1200
CHUNK_SIZE_TABLE=1800
CHUNK_OVERLAP=150
HYBRID_FETCH_K_MULTIPLIER=6
HYBRID_RRF_K=60
HYBRID_VECTOR_WEIGHT=1.0
HYBRID_KEYWORD_WEIGHT=1.0
BM25_K1=1.5
BM25_B=0.75
RETRIEVAL_TOP_K=5
MAX_REVIEW_LOOPS=2
```

## 데이터 준비

1. 삼성전자 사업보고서 PDF를 아래 경로에 배치

```text
data/raw/samsung_report.pdf
```

2. 첫 실행 시 자동 인덱싱 또는 `--rebuild-index`로 강제 재구축

## 실행 방법

### 기본 실행

```bash
python -m src.main --query "삼성전자의 투자 포인트와 리스크를 정리해줘"
```

### PDF 경로 지정

```bash
python -m src.main \
  --query "삼성전자 반도체 사업 중심으로 경쟁력과 위험 요인을 분석해줘" \
  --pdf-path "data/raw/samsung_report.pdf"
```

### 인덱스 재생성 + 디버그 로그

```bash
python -m src.main --query "삼성전자 투자 관점 정리" --rebuild-index --debug
```

## 테스트

### 기본(오프라인) 테스트

```bash
pytest
```

### 실API 통합 테스트(옵션)

```bash
pytest -m integration
```

## 디버깅 로그 확인

- 실행 로그 파일(`logs/run_{timestamp}.log`)에 에이전트별 로그가 기록됩니다.
  - `agent.{agent_name} | input=...`
  - `agent.{agent_name} | tool_call=...`
  - `agent.{agent_name} | output=...`
- 최종 JSON(`reports/{timestamp}_{slug}.json`)의 `debug_logs` 필드에 실행 단위 로그가 누적됩니다.
  - 각 항목: `agent`, `input`, `tool_calls`, `rag_sources`, `output`

## 아키텍처 요약

### 멀티에이전트 구성

1. 쿼리 재작성 (초기 에이전트별 질의 분해 + 리뷰 실패 시 재작성)
2. 회사 리서처 (`doc_search`)
3. 마켓 분석가 (`doc_search`, `web_search`)
4. 경쟁사 분석가 (`doc_search`, `web_search`)
5. 위험 확인 (`doc_search`, `web_search`)
6. 리뷰어 (도구 없음)
7. 투자 판단 (`doc_search`, `web_search` 선택 보강)
8. 투자 보고서 작성 (도구 없음)

### 그래프 흐름

- 기본: 초기 쿼리 재작성 -> 회사 -> 시장 -> 경쟁 -> 리스크 -> 리뷰
- 리뷰 충분: 투자 판단 -> 보고서
- 리뷰 부족: 쿼리 재작성 -> 대상 에이전트만 재실행 -> 리뷰 재진입
- `MAX_REVIEW_LOOPS` 초과 시 강제 판단 진행 및 경고 기록

## 라이브러리 선택 이유

- `langgraph`: 상태 기반 멀티에이전트 라우팅/루프 제어
- `langchain-openai`: 최신 OpenAI 모델/임베딩 연동
- `faiss-cpu`: 로컬 인덱스 기반 빠른 벡터 검색
- `pymupdf` + `pdfplumber`: 텍스트/표 추출 분리
- `duckduckgo-search`: 가벼운 웹 검색 보강
- `pydantic`: structured output 강제 및 검증

## 향후 확장 포인트

1. 다문서/다기업 인덱스(문서 ID 필터 강화)
2. BM25 + 벡터 하이브리드 검색
3. rerank 모델 훅 추가
4. 웹 검색 provider 다중화(뉴스 API, 상용 검색 API)
5. 투자 판단의 근거 점수화/설명가능성 강화
6. 비동기 실행 및 병렬화
