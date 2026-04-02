# PDF 청킹/검색 품질 개선 정리

## 1) 문제 정의
- PDF 인제스트에서 표 영역이 `text`와 `table`에 동시에 반영되어, 검색 근거가 중복/혼합되는 문제가 있었다.
- `doc_search`에서 `chunk_type` 필터를 쉽게 적용할 수 없어, 검색 단계에서 타입 제어가 어려웠다.
- 청킹 결과에 exact duplicate가 남아 `top_k` 근거 다양성을 떨어뜨릴 수 있었다.

## 2) 원인
- `PyMuPDF` 텍스트 블록 추출 시 표 영역 제외 로직이 없었다.
- 검색 호출부에서 `chunk_type` 필터를 명시적으로 사용하지 않았다.
- 청킹 후 중복 제거 단계가 없었다.

## 3) 적용한 해결책

### A. 표 bbox와 겹치는 텍스트 블록 제외
- 파일: [src/retrieval/loaders.py](/c:/Users/ilove/Desktop/investment_agent/src/retrieval/loaders.py)
- 변경 내용:
  - `pdfplumber.find_tables()`로 표와 bbox를 함께 수집
  - 텍스트 블록 bbox와 표 bbox의 겹침 비율(`>= 0.2`) 계산
  - 겹치는 텍스트 블록은 `chunk_type=text`에서 제외
  - `find_tables()` 실패 시 `extract_tables()`로 폴백

### B. 검색 `chunk_type` 필터 추가
- 파일: [src/tools/doc_search.py](/c:/Users/ilove/Desktop/investment_agent/src/tools/doc_search.py)
- 변경 내용:
  - `doc_search(..., chunk_type="text" | "table")` 파라미터 추가
  - 기존 `filters`와 병합하여 벡터 검색에 전달
- 적용 위치:
  - [src/agents/company_researcher.py](/c:/Users/ilove/Desktop/investment_agent/src/agents/company_researcher.py)
  - [src/agents/market_analyst.py](/c:/Users/ilove/Desktop/investment_agent/src/agents/market_analyst.py)
  - [src/agents/competitor_analyst.py](/c:/Users/ilove/Desktop/investment_agent/src/agents/competitor_analyst.py)
  - [src/agents/risk_checker.py](/c:/Users/ilove/Desktop/investment_agent/src/agents/risk_checker.py)
  - [src/agents/investment_decider.py](/c:/Users/ilove/Desktop/investment_agent/src/agents/investment_decider.py)
  - 현재는 문서 검색을 `chunk_type="text"`로 명시해 타입 혼입을 줄였다.

### C. dedupe 단계 추가
- 파일: [src/retrieval/chunkers.py](/c:/Users/ilove/Desktop/investment_agent/src/retrieval/chunkers.py)
- 변경 내용:
  - `dedupe_chunk_records()` 추가
  - `(document_id, chunk_type, compact_text(text))` 기준 exact 중복 제거
  - dedupe 이후 `chunk_id`를 다시 연속 부여
- 파일: [src/retrieval/ingest.py](/c:/Users/ilove/Desktop/investment_agent/src/retrieval/ingest.py)
  - 인제스트 파이프라인에서 dedupe를 기본 단계로 연결

## 4) chunks before / after

기준:
- before: [before/chunks.jsonl](/c:/Users/ilove/Desktop/investment_agent/before/chunks.jsonl)
- after: [data/processed/chunks.jsonl](/c:/Users/ilove/Desktop/investment_agent/data/processed/chunks.jsonl) (수정 코드로 재생성)

| 항목 | Before | After |
|---|---:|---:|
| 총 청크 수 | 1,961 | 1,738 |
| text 청크 수 | 830 | 613 |
| table 청크 수 | 1,131 | 1,125 |
| exact duplicate 그룹 수 | 6 | 0 |
| exact duplicate 항목 수 | 12 | 0 |
| text+table 동시 존재 페이지 수 | 498 | 496 |

요약:
- 표와 겹친 텍스트 제거 영향으로 `text` 청크가 크게 감소했다.
- dedupe 단계로 exact 중복이 0이 되었다.

## 5) 검증
- 테스트: `pytest -q`
- 결과: `8 passed`
- 추가/수정 테스트:
  - [tests/test_tools.py](/c:/Users/ilove/Desktop/investment_agent/tests/test_tools.py): `chunk_type` 필터 병합 전달 검증
  - [tests/test_chunkers.py](/c:/Users/ilove/Desktop/investment_agent/tests/test_chunkers.py): dedupe 동작/재인덱싱 검증

## 6) 참고
- `data/processed/chunks.jsonl`은 새 로직으로 갱신했다.
- 벡터 인덱스까지 새 청크 기준으로 맞추려면 `--rebuild-index`로 재생성하면 된다.

---

# 이번 대화에서 발견한 문제와 해결 정리

## 1) 에이전트 디버깅이 어려움 (누가 무엇을 했는지 추적 불가)

### 문제
- 실행 로그에 HTTP 요청 정도만 보이고, 에이전트 단위 입력/출력, 툴 호출, RAG 근거가 한 번에 보이지 않았다.

### 해결
- 에이전트 공통 베이스에 구조화 실행 로그를 추가했다.
  - `input`: user_query, effective_query, query_override 등
  - `tool_calls`: tool 이름, query, top_k, 결과 개수/요약
  - `rag_sources`: 문서 chunk 출처 메타데이터
  - `output`: 에이전트 최종 structured 출력
- 그래프 상태에 `debug_logs`를 추가해 에이전트 실행 로그를 누적 저장하도록 변경했다.
- `doc_search`, `web_search`에도 쿼리/결과 수 로그를 남기도록 보강했다.

### 적용 파일
- `src/agents/base.py`
- `src/graph/builder.py`
- `src/graph/state.py`
- `src/schemas/state.py`
- `src/main.py`
- `src/tools/doc_search.py`
- `src/tools/web_search.py`

---

## 2) 초기 쿼리가 단순해서 에이전트 역할별 탐색이 약함

### 문제
- 기존 흐름은 `회사 -> 시장 -> 경쟁 -> 리스크`를 먼저 실행하고, 리뷰 실패 시에만 재작성 에이전트가 동작했다.
- 그래서 초기에 각 에이전트가 거의 비슷한 쿼리로 동작했다.

### 해결
- 그래프 시작점에 `initial_query_rewriter`를 추가했다.
- 이제 처음부터 쿼리 재작성 에이전트가 4개 대상(회사/시장/경쟁/리스크)별 질의를 만든 뒤 각 에이전트에 전달한다.
- 리뷰 실패 시 재작성 루프는 기존대로 유지했다.

### 적용 파일
- `src/graph/builder.py`
- `src/agents/query_rewriter.py`
- `src/prompts/query_rewriter.py`
- `tests/test_graph_smoke.py`

---

## 3) JSON은 꽉 차 있는데 Markdown에서 "정보가 충분하지 않습니다"가 반복됨

### 문제
- `report_result.sections`에는 내용이 있었는데, 렌더된 md에서는 다수 섹션이 fallback 문구로 출력됐다.

### 원인
- 렌더러는 고정 제목 6개만 매칭한다.
- 그런데 LLM이 `1. 회사 개요`, `2. DX 부문 주요 제품 및 매출`처럼 다른 heading을 생성해 key 매칭이 실패했다.

### 해결 (이번 요청 기준으로 우선 2개 적용)
- 프롬프트 강제:
  - 허용 heading 6개만 사용
  - 정확히 동일 문자열 사용
  - 숫자/접두어 금지
- 스키마 강제:
  - `ReportSection.heading`을 `Literal[...]`로 제한

### 적용 파일
- `src/prompts/report_writer.py`
- `src/schemas/report.py`
- `tests/test_schemas.py`

---

## 검증 결과
- 테스트: `10 passed, 1 deselected`
- 실행 결과:
  - 로그 파일에서 에이전트별 `input/tool_call/output/execution` 확인 가능
  - 결과 JSON의 `debug_logs`에서 실행 추적 가능

---

## 참고
- 렌더러 heading 정규화(번호 제거/유사어 매핑)는 아직 적용하지 않았다.
- 현재는 "프롬프트 + 스키마"로 heading을 강제하는 방식이 우선 적용된 상태다.

