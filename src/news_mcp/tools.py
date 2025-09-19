"""News API client and tool implementations."""

import os
from datetime import datetime
from typing import Any, Optional
import httpx
import json


class NewsAPIError(Exception):
    """Custom exception for News API errors."""
    pass


class NewsAPIClient:
    """Client for interacting with the News API."""

    def __init__(self):
        """Initialize the News API client."""
        self.api_key = os.getenv("NEWS_API_KEY")
        if not self.api_key:
            raise NewsAPIError("NEWS_API_KEY environment variable is required")

        self.base_url = "https://newsapi.org/v2"
        self.headers = {
            "X-API-Key": self.api_key,
            "User-Agent": "News-API-MCP-Server/0.1.0"
        }

    async def _make_request(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        """Make an HTTP request to the News API."""
        url = f"{self.base_url}/{endpoint}"

        # Filter out None values from params
        filtered_params = {k: v for k, v in params.items() if v is not None}

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, headers=self.headers, params=filtered_params)
                response.raise_for_status()

                data = response.json()

                # Check for API-specific errors
                if data.get("status") == "error":
                    error_code = data.get("code", "unknown")
                    error_message = data.get("message", "Unknown error")
                    raise NewsAPIError(f"API Error ({error_code}): {error_message}")

                return data

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 401:
                    raise NewsAPIError("Invalid API key. Please check your NEWS_API_KEY environment variable.")
                elif e.response.status_code == 429:
                    raise NewsAPIError("Rate limit exceeded. Please try again later.")
                elif e.response.status_code >= 500:
                    raise NewsAPIError("News API server error. Please try again later.")
                else:
                    raise NewsAPIError(f"HTTP error {e.response.status_code}: {e.response.text}")

            except httpx.RequestError as e:
                raise NewsAPIError(f"Network error: {str(e)}")

    def _format_articles(self, articles: list[dict[str, Any]], show_content: bool = True) -> str:
        """Format articles for human-readable display."""
        if not articles:
            return "No articles found."

        formatted_articles = []
        for i, article in enumerate(articles, 1):
            title = article.get("title", "No title")
            author = article.get("author", "Unknown author")
            source = article.get("source", {}).get("name", "Unknown source")
            published_at = article.get("publishedAt", "")
            url = article.get("url", "")
            description = article.get("description", "No description available")

            # Format the published date
            if published_at:
                try:
                    dt = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                    published_at = dt.strftime("%Y-%m-%d %H:%M UTC")
                except:
                    pass

            article_text = f"{i}. **{title}**\n"
            article_text += f"   Source: {source}\n"
            article_text += f"   Author: {author}\n"
            article_text += f"   Published: {published_at}\n"
            if description:
                article_text += f"   Description: {description}\n"
            article_text += f"   URL: {url}\n"

            formatted_articles.append(article_text)

        return "\n".join(formatted_articles)

    def _format_sources(self, sources: list[dict[str, Any]]) -> str:
        """Format news sources for human-readable display."""
        if not sources:
            return "No sources found."

        formatted_sources = []
        for i, source in enumerate(sources, 1):
            name = source.get("name", "Unknown")
            id_str = source.get("id", "unknown")
            description = source.get("description", "No description")
            url = source.get("url", "")
            category = source.get("category", "general")
            language = source.get("language", "unknown")
            country = source.get("country", "unknown")

            source_text = f"{i}. **{name}** (ID: {id_str})\n"
            source_text += f"   Category: {category.title()}\n"
            source_text += f"   Language: {language.upper()}\n"
            source_text += f"   Country: {country.upper()}\n"
            source_text += f"   Description: {description}\n"
            if url:
                source_text += f"   Website: {url}\n"

            formatted_sources.append(source_text)

        return "\n".join(formatted_sources)

    async def search_articles(
        self,
        q: Optional[str] = None,
        sources: Optional[str] = None,
        domains: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        language: Optional[str] = None,
        sort_by: Optional[str] = None,
        page_size: Optional[int] = None,
        page: Optional[int] = None
    ) -> str:
        """Search for articles using the News API /v2/everything endpoint."""

        if not any([q, sources, domains]):
            return "Error: At least one of 'q' (query), 'sources', or 'domains' must be provided."

        params = {
            "q": q,
            "sources": sources,
            "domains": domains,
            "from": from_date,
            "to": to_date,
            "language": language,
            "sortBy": sort_by or "publishedAt",
            "pageSize": page_size or 20,
            "page": page or 1
        }

        try:
            data = await self._make_request("everything", params)
            articles = data.get("articles", [])
            total_results = data.get("totalResults", 0)

            result = f"Found {total_results} articles matching your search criteria.\n"
            result += f"Showing page {page or 1} with {len(articles)} articles:\n\n"
            result += self._format_articles(articles)

            return result

        except NewsAPIError as e:
            return f"Error searching articles: {str(e)}"

    async def get_top_headlines(
        self,
        country: Optional[str] = None,
        category: Optional[str] = None,
        sources: Optional[str] = None,
        q: Optional[str] = None,
        page_size: Optional[int] = None,
        page: Optional[int] = None
    ) -> str:
        """Get top headlines using the News API /v2/top-headlines endpoint."""

        # Validate that we don't mix country/category with sources
        if sources and (country or category):
            return "Error: Cannot mix 'sources' parameter with 'country' or 'category'."

        params = {
            "country": country,
            "category": category,
            "sources": sources,
            "q": q,
            "pageSize": page_size or 20,
            "page": page or 1
        }

        try:
            data = await self._make_request("top-headlines", params)
            articles = data.get("articles", [])
            total_results = data.get("totalResults", 0)

            result = f"Found {total_results} top headlines.\n"
            result += f"Showing page {page or 1} with {len(articles)} articles:\n\n"
            result += self._format_articles(articles)

            return result

        except NewsAPIError as e:
            return f"Error getting top headlines: {str(e)}"

    async def get_news_sources(
        self,
        category: Optional[str] = None,
        language: Optional[str] = None,
        country: Optional[str] = None
    ) -> str:
        """Get available news sources using the News API /v2/sources endpoint."""

        params = {
            "category": category,
            "language": language,
            "country": country
        }

        try:
            data = await self._make_request("top-headlines/sources", params)
            sources = data.get("sources", [])

            result = f"Found {len(sources)} news sources"
            if category or language or country:
                filters = []
                if category:
                    filters.append(f"category: {category}")
                if language:
                    filters.append(f"language: {language}")
                if country:
                    filters.append(f"country: {country}")
                result += f" (filtered by {', '.join(filters)})"
            result += ":\n\n"
            result += self._format_sources(sources)

            return result

        except NewsAPIError as e:
            return f"Error getting news sources: {str(e)}"