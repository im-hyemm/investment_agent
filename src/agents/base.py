"""에이전트 공통 베이스."""

from __future__ import annotations

import json
import logging
from typing import Any, Generic, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from src.schemas.common import SourceItem
from src.services.llm_factory import invoke_structured


TOutput = TypeVar("TOutput", bound=BaseModel)


class BaseStructuredAgent(Generic[TOutput]):
    """Structured output 기반 에이전트 베이스 클래스."""

    def __init__(self, model: ChatOpenAI, retrieval_top_k: int = 5, agent_name: str | None = None):
        self.model = model
        self.retrieval_top_k = retrieval_top_k
        self.agent_name = agent_name or self.__class__.__name__
        self._latest_execution_log: dict[str, Any] | None = None

    def _invoke_model(
        self,
        output_model: type[TOutput],
        system_prompt: str,
        user_prompt: str,
    ) -> TOutput:
        """공통 structured 호출을 수행한다."""

        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        return invoke_structured(
            model=self.model,
            model_cls=output_model,
            messages=messages,
            retries=2,
        )

    def _agent_logger(self) -> logging.Logger:
        """에이전트 전용 로거를 반환한다."""

        return logging.getLogger(f"agent.{self.agent_name}")

    def _start_execution_log(
        self,
        state: dict[str, Any],
        query: str,
        query_override: str | None = None,
    ) -> dict[str, Any]:
        """에이전트 실행 로그 객체를 초기화한다."""

        execution_log: dict[str, Any] = {
            "agent": self.agent_name,
            "input": {
                "user_query": state.get("user_query"),
                "effective_query": query,
                "query_override": query_override,
                "normalized_company_name": state.get("normalized_company_name"),
            },
            "tool_calls": [],
            "rag_sources": [],
            "output": None,
        }
        self._agent_logger().info(
            "input=%s",
            json.dumps(execution_log["input"], ensure_ascii=False),
        )
        return execution_log

    @staticmethod
    def _compact_text(value: str, max_length: int = 240) -> str:
        """로그 출력을 위해 텍스트를 압축한다."""

        compact = " ".join(value.split())
        if len(compact) <= max_length:
            return compact
        return f"{compact[:max_length]}..."

    def _record_doc_tool_call(
        self,
        execution_log: dict[str, Any],
        *,
        query: str,
        top_k: int,
        chunk_type: str | None,
        filters: dict[str, Any] | None,
        results: list[dict[str, Any]],
    ) -> None:
        """doc_search 호출 로그를 기록한다."""

        tool_event = {
            "tool": "doc_search",
            "query": query,
            "top_k": top_k,
            "chunk_type": chunk_type,
            "filters": filters or {},
            "result_count": len(results),
            "results": [
                {
                    "document_id": item.get("document_id", ""),
                    "source_name": item.get("source_name", ""),
                    "page_number": item.get("page_number"),
                    "section_title": item.get("section_title", ""),
                    "chunk_id": item.get("chunk_id", ""),
                    "score": item.get("score", 0.0),
                    "snippet": self._compact_text(str(item.get("text", ""))),
                }
                for item in results
            ],
        }
        execution_log["tool_calls"].append(tool_event)
        execution_log["rag_sources"].extend(
            [
                {
                    "source_type": "doc",
                    "document_id": item.get("document_id", ""),
                    "source_name": item.get("source_name", ""),
                    "page_number": item.get("page_number"),
                    "section_title": item.get("section_title", ""),
                    "chunk_id": item.get("chunk_id", ""),
                    "score": item.get("score", 0.0),
                }
                for item in results
            ]
        )
        self._agent_logger().info("tool_call=%s", json.dumps(tool_event, ensure_ascii=False))

    def _record_web_tool_call(
        self,
        execution_log: dict[str, Any],
        *,
        query: str,
        top_k: int,
        results: list[dict[str, str]],
    ) -> None:
        """web_search 호출 로그를 기록한다."""

        tool_event = {
            "tool": "web_search",
            "query": query,
            "top_k": top_k,
            "result_count": len(results),
            "results": [
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": self._compact_text(str(item.get("snippet", ""))),
                }
                for item in results
            ],
        }
        execution_log["tool_calls"].append(tool_event)
        self._agent_logger().info("tool_call=%s", json.dumps(tool_event, ensure_ascii=False))

    def _finalize_execution_log(self, execution_log: dict[str, Any], output: BaseModel) -> None:
        """에이전트 최종 출력 로그를 기록한다."""

        output_data = output.model_dump(mode="json")
        execution_log["output"] = output_data
        self._latest_execution_log = execution_log

        logger = self._agent_logger()
        logger.info("output=%s", json.dumps(output_data, ensure_ascii=False))
        logger.info("execution=%s", json.dumps(execution_log, ensure_ascii=False))

    def pop_execution_log(self) -> dict[str, Any] | None:
        """최근 실행 로그를 반환하고 버퍼를 비운다."""

        execution_log = self._latest_execution_log
        self._latest_execution_log = None
        return execution_log

    @staticmethod
    def _format_doc_context(doc_results: list[dict[str, Any]]) -> str:
        """문서 검색 결과를 LLM 컨텍스트 문자열로 변환한다."""

        if not doc_results:
            return "문서 검색 결과가 없습니다."

        lines: list[str] = []
        for index, item in enumerate(doc_results, start=1):
            lines.append(
                "\n".join(
                    [
                        f"[DOC {index}]",
                        f"제목: {item.get('source_name', '문서')}",
                        f"페이지: {item.get('page_number')}",
                        f"섹션: {item.get('section_title', '미상')}",
                        f"타입: {item.get('chunk_type', 'text')}",
                        f"점수: {item.get('score', 0.0)}",
                        f"본문: {item.get('text', '')}",
                    ]
                )
            )
        return "\n\n".join(lines)

    @staticmethod
    def _format_web_context(web_results: list[dict[str, str]]) -> str:
        """웹 검색 결과를 LLM 컨텍스트 문자열로 변환한다."""

        if not web_results:
            return "웹 검색 결과가 없습니다."

        lines: list[str] = []
        for index, item in enumerate(web_results, start=1):
            lines.append(
                "\n".join(
                    [
                        f"[WEB {index}]",
                        f"제목: {item.get('title', '')}",
                        f"URL: {item.get('url', '')}",
                        f"요약: {item.get('snippet', '')}",
                    ]
                )
            )
        return "\n\n".join(lines)

    @staticmethod
    def _source_items_from_doc(doc_results: list[dict[str, Any]]) -> list[SourceItem]:
        """문서 검색 결과를 SourceItem으로 변환한다."""

        sources: list[SourceItem] = []
        for item in doc_results:
            snippet = str(item.get("text", "")).strip()
            if not snippet:
                continue
            sources.append(
                SourceItem(
                    source_type="doc",
                    title=str(item.get("source_name", "문서")),
                    page=item.get("page_number"),
                    url=None,
                    snippet=snippet[:300],
                )
            )
        return sources

    @staticmethod
    def _source_items_from_web(web_results: list[dict[str, str]]) -> list[SourceItem]:
        """웹 검색 결과를 SourceItem으로 변환한다."""

        sources: list[SourceItem] = []
        for item in web_results:
            snippet = str(item.get("snippet", "")).strip()
            if not snippet:
                continue
            sources.append(
                SourceItem(
                    source_type="web",
                    title=item.get("title", "웹 검색"),
                    page=None,
                    url=item.get("url"),
                    snippet=snippet[:300],
                )
            )
        return sources

    @staticmethod
    def _state_to_json(state_subset: dict[str, Any]) -> str:
        """상태 일부를 JSON 문자열로 직렬화한다."""

        return json.dumps(state_subset, ensure_ascii=False, default=str, indent=2)
