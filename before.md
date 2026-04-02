# before.md

## 현재 시스템 한 줄 요약
- 이 프로젝트는 **단일 기업 PDF(삼성전자 사업보고서)**를 기반으로, RAG 검색 결과를 8개 역할 에이전트가 분업 처리하고, 리뷰-재탐색 루프를 거쳐 최종 투자 판단/보고서를 생성하는 **LangGraph 기반 Agentic AI**다.

## 1) 현재 RAG 전략 (MVP 기준)

### 1-1. 데이터 소스
- 1차 버전 데이터: `data/raw/samsung_report.pdf` 1개
- 문서 성격: 텍스트 + 표(병합 셀/빈 셀 포함)

### 1-2. 인제스트 파이프라인
1. **PDF 로딩 (`HybridPdfLoader`)**
- 텍스트: PyMuPDF(`fitz`)의 block 추출
- 표: pdfplumber의 `extract_tables()` 추출
- 페이지별로 `section_title` 추정, `block_order` 유지
- 텍스트/표를 `chunk_type`으로 분리 (`text`, `table`)

2. **표 정규화 (`table_parser`)**
- 빈 셀 전방 채우기(forward fill)
- 헤더 상속(1행 빈 셀을 2행으로 보완)
- 검색 친화 포맷으로 변환
  - `[표 제목] ...`
  - `열: ...`
  - `행1: ...`

3. **청킹 (`chunkers`)**
- 텍스트: 섹션/페이지/블록 결합 후 recursive splitter
- 표: 표 전용 chunk size 정책 적용
- 짧은 청크 제거(`min_chunk_length`)
- 메타데이터 유지:
  - `document_id`, `source_name`, `page_number`, `section_title`, `chunk_type`, `block_order`, `chunk_id`

4. **저장/인덱싱 (`ingest`)**
- 청크 저장: `data/processed/chunks.jsonl`
- 벡터 인덱스: FAISS (`data/processed/index`)
- 임베딩: `text-embedding-3-small`
- 빈 문자열은 인덱싱 제외

### 1-3. 검색 전략 (`doc_search`, `web_search`)

#### `doc_search`
- FAISS 유사도 검색 + score 반환
- 반환 필드 정규화:
  - `document_id`, `source_name`, `page_number`, `section_title`, `chunk_id`, `text`, `chunk_type`, `score`
- 빈 질의 방어
- metadata filter 인터페이스 제공(확장 대비)
- rerank 훅 자리(`rerank_hook`) 확보

#### `web_search`
- DuckDuckGo provider 래퍼
- 반환 필드 정규화:
  - `title`, `url`, `snippet`
- 네트워크/라이브러리 실패 시 **빈 결과 fallback** (워크플로우 지속)

### 1-4. 컨텍스트 구성 방식
- 각 에이전트는 검색 결과를 `[DOC n]`, `[WEB n]` 형태 문자열 컨텍스트로 구성
- LLM 응답이 `source_items`를 못 채우면, 검색 결과에서 자동 보정
- 즉, **최소한 출처가 비어 있지 않도록 방어**

### 1-5. 인덱스 재사용 정책
- 기본: `index.faiss`가 있으면 재사용
- `--rebuild-index` 또는 인덱스 미존재 시 재생성

---

## 2) Agent 흐름 (LangGraph)

## 2-1. 에이전트 구성과 도구 사용
1. 회사 리서처: `doc_search`
2. 마켓 분석가: `doc_search`, `web_search`
3. 경쟁사 분석가: `doc_search`, `web_search`
4. 위험 확인: `doc_search`, `web_search`
5. 리뷰어: 도구 없음
6. 쿼리 재작성: 도구 없음
7. 투자 판단: 필요 시 `doc_search`, `web_search` 추가 보강
8. 투자 보고서 작성: 도구 없음

## 2-2. 기본 그래프
- `START -> company -> market -> competitor -> risk -> review`
- 리뷰 결과 분기:
  - 충분: `decision -> report -> END`
  - 부족: `query_rewriter -> rerun_dispatch -> (선택 에이전트 재실행) -> review`

## 2-3. 재탐색/재실행 로직
- 리뷰어가 `missing_slots`, `rerun_agents`를 구조적으로 반환
- 쿼리 재작성 에이전트가 `target_agent`별 `rewritten_query` 생성
- `rerun_dispatch`가 대상 에이전트를 순차 호출
- 재실행 시 원래 질의 대신 `query_override` 사용

## 2-4. 무한 루프 방지
- `retry_count` 추적
- `MAX_REVIEW_LOOPS` 초과 시 `forced_decision` 노드로 이동
- `insufficient_warning` 기록 후 투자 판단 강행

## 2-5. 상태(State) 중심 제어
핵심 필드:
- `user_query`, `normalized_company_name`
- `company_research`, `market_analysis`, `competitor_analysis`, `risk_analysis`
- `review_result`, `rewritten_queries`
- `decision_result`, `report_result`
- `retry_count`, `trace_logs`
- `pending_rerun_agents`, `rerun_index`, `insufficient_warning`

---

## 3) Structured Output 강제 전략
- 모든 에이전트는 Pydantic 모델 출력 강제
- `model.with_structured_output(...)` 사용
- 파싱 실패 시 재시도(retries=2)
- 실패 누적 시 예외 발생
- 최종 state도 `GraphStateModel`로 검증 후 저장

---

## 4) 실행 산출물
- Markdown 보고서: `reports/{timestamp}_{slug}.md`
- 전체 structured 결과: `reports/{timestamp}_{slug}.json`
- 실행 로그: `logs/run_{timestamp}.log`

---

## 5) 면접/소개 시 강조 포인트
- 단순 문서 요약이 아니라, **역할 분업 + 리뷰 루프**를 가진 Agentic 워크플로우
- PDF 표 데이터 품질 이슈(병합/빈 셀)를 고려한 **표 정규화 기반 RAG**
- 도구 실패(web)에도 파이프라인이 멈추지 않는 **graceful degradation**
- 모든 결과를 structured JSON으로 남겨 **감사 가능성/재현성** 확보
- 현재는 단일 PDF MVP지만, 인터페이스를 분리해 다문서/하이브리드 검색으로 확장 가능

---

## 6) 현재 한계 (솔직한 설명 포인트)
- 섹션 제목 추정이 휴리스틱 기반이라 고정밀 구조 파싱은 아님
- rerank/BM25 hybrid는 인터페이스만 있고 아직 미적용
- 기본은 순차 실행(병렬 최적화 미적용)
- 웹 검색은 DuckDuckGo 단일 provider

---

## 7) 다음 확장 로드맵 (before 이후)
1. 다기업/다문서 인덱스 + 문서/기간 필터 고도화
2. BM25 + dense hybrid + reranker 적용
3. 재작성 품질 개선(슬롯별 템플릿/정책)
4. 증거 그래프 기반 판단 근거 점수화
5. 병렬 실행 및 비용/지연 최적화
