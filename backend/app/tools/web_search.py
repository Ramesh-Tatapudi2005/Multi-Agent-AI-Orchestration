"""
Web search tool — searches the web using DuckDuckGo (free, no API key).

WHY THIS FILE EXISTS:
    Enables the Research agent to find current information from the web.
    Uses DuckDuckGo's search API via the duckduckgo-search library —
    no API key required, works immediately out of the box.

RESPONSIBILITIES:
    - Accept a search query
    - Execute a web search via DuckDuckGo
    - Return structured search results (title, URL, snippet)
    - Handle rate limiting and errors gracefully

COMMUNICATES WITH:
    - DuckDuckGo search API (via duckduckgo-search library)
    - BaseTool (inherits interface)
    - Researcher agent (invoked by)

DESIGN DECISIONS:
    - duckduckgo-search library: free, no registration, no API key
    - Max results configurable (default 5)
    - Run search in executor thread (library is synchronous)
    - Gracefully handle empty results
"""

from __future__ import annotations

import asyncio
from typing import Any, ClassVar

from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.tools.base import BaseTool

logger = get_logger(__name__)


class WebSearchInput(BaseModel):
    """Validated input for the Web Search tool."""

    query: str = Field(
        default="",
        min_length=1,
        max_length=500,
        description="Search query string",
        examples=["latest AI developments 2024", "Python FastAPI best practices"],
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum number of search results to return",
    )

    def __init__(self, **data: Any):
        if 'search_query' in data and 'query' not in data:
            data['query'] = data.pop('search_query')
        super().__init__(**data)


class WebSearchTool(BaseTool):
    """Searches the web using DuckDuckGo (free, no API key required)."""

    name: ClassVar[str] = "web_search"
    description: ClassVar[str] = (
        "Search the web for current information. "
        "Returns titles, URLs, and snippets from search results."
    )
    input_schema: ClassVar[type[BaseModel]] = WebSearchInput
    timeout_seconds: ClassVar[int] = 20

    async def _execute(self, validated_input: BaseModel) -> dict[str, Any]:
        """
        Execute a web search.

        Runs the DuckDuckGo search in a thread executor since the
        duckduckgo-search library is synchronous.
        """
        query = validated_input.query  # type: ignore[attr-defined]
        max_results = validated_input.max_results  # type: ignore[attr-defined]

        # Run sync search in thread executor
        results = await asyncio.get_event_loop().run_in_executor(
            None,
            self._sync_search,
            query,
            max_results,
        )

        return {
            "query": query,
            "results_count": len(results),
            "results": results,
        }

    @staticmethod
    def _sync_search(query: str, max_results: int) -> list[dict[str, str]]:
        """
        Perform synchronous DuckDuckGo search.

        Args:
            query: Search query string.
            max_results: Maximum number of results.

        Returns:
            List of search result dicts with title, url, snippet.
        """
        try:
            from duckduckgo_search import DDGS

            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", ""),
                    })

            return results

        except ImportError:
            logger.warning("duckduckgo_search_not_installed")
            return [{
                "title": "Search unavailable",
                "url": "",
                "snippet": f"DuckDuckGo search library not installed. Query: {query}",
            }]
        except Exception as e:
            logger.error("web_search_failed", query=query, error=str(e))
            return [{
                "title": "Search error",
                "url": "",
                "snippet": f"Search failed: {str(e)}",
            }]
