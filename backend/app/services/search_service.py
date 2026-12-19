import asyncio

from tavily import TavilyClient
from app.core.config import settings


class SearchService:

    def __init__(self):
        self.client = TavilyClient(
            api_key=settings.TAVILY_API_KEY
        )

    def should_search(self, query: str) -> bool:

        search_keywords = [
            "latest",
            "current",
            "today",
            "recent",
            "this week",
            "this month",
            "news",
            "search the web",
            "search online",
            "look up",
            "web search",
            "up-to-date",
        ]

        normalized_query = query.lower()

        # Current time is already handled by our dynamic system prompt.
        if "current time" in normalized_query:
            return False

        return any(
            keyword in normalized_query
            for keyword in search_keywords
        )

    def _search_web(self, query: str) -> dict:

        return self.client.search(
            query=query,
            search_depth="basic",
            max_results=5,
            include_published_date=True,
            include_usage=True
        )

    async def search_web(self, query: str) -> dict:

        response = await asyncio.to_thread(
            self._search_web,
            query
        )

        results = []

        for item in response.get("results", []):

            results.append({
            "title": item.get("title"),
            "url": item.get("url"),
            "content": item.get("content"),
            "score": item.get("score"),
            "published_date": item.get("published_date")
        })

        return {
            "query": query,
            "results": results,
            "usage": response.get("usage"),
            "request_id": response.get("request_id"),
            "response_time": response.get("response_time")
        }

search_service = SearchService()