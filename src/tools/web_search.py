"""웹 검색 도구."""

from __future__ import annotations

import logging
from typing import Protocol

try:
    from duckduckgo_search import DDGS
except Exception:  # pragma: no cover - 선택적 의존성 실패 방어
    DDGS = None  # type: ignore


LOGGER = logging.getLogger(__name__)


class WebSearchProvider(Protocol):
    """웹 검색 제공자 인터페이스."""

    def search(self, query: str, top_k: int = 5) -> list[dict[str, str]]:
        """웹 검색을 수행한다."""


class DuckDuckGoProvider:
    """DuckDuckGo 기반 웹 검색 구현."""

    def search(self, query: str, top_k: int = 5) -> list[dict[str, str]]:
        """DuckDuckGo 검색 결과를 정규화해 반환한다."""

        if DDGS is None:
            LOGGER.warning("duckduckgo-search 라이브러리를 로드하지 못했습니다.")
            return []

        if not query.strip():
            return []

        with DDGS() as ddgs:
            raw_results = ddgs.text(query, max_results=top_k) or []

        normalized: list[dict[str, str]] = []
        for item in raw_results:
            normalized.append(
                {
                    "title": str(item.get("title", "")),
                    "url": str(item.get("href", "")),
                    "snippet": str(item.get("body", "")),
                }
            )
        return normalized[:top_k]


_DEFAULT_PROVIDER: WebSearchProvider = DuckDuckGoProvider()


def set_web_search_provider(provider: WebSearchProvider) -> None:
    """기본 웹 검색 제공자를 교체한다."""

    global _DEFAULT_PROVIDER
    _DEFAULT_PROVIDER = provider


def web_search(query: str, top_k: int = 5) -> list[dict[str, str]]:
    """웹 검색을 수행하고 실패 시 빈 결과로 복구한다.

    Args:
        query: 검색 질의.
        top_k: 반환 개수.

    Returns:
        list[dict[str, str]]: 정규화된 웹 검색 결과.
    """

    try:
        results = _DEFAULT_PROVIDER.search(query=query, top_k=top_k)
        LOGGER.info(
            "web_search query=%s top_k=%s result_count=%s",
            query,
            top_k,
            len(results),
        )
        return results
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.warning("web_search 실패, 빈 결과로 대체합니다: %s", exc)
        return []
