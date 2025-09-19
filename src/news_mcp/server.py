"""Main MCP server implementation for News API integration."""

import asyncio
import os
import sys
from typing import Any, Sequence

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
)
from pydantic import AnyUrl

from .tools import NewsAPIClient


class NewsAPIMCPServer:
    """MCP Server for News API integration."""

    def __init__(self):
        """Initialize the News API MCP server."""
        self.server = Server("news-api-mcp-server")
        self.api_client = NewsAPIClient()
        self._setup_handlers()

    def _setup_handlers(self):
        """Set up MCP server handlers."""

        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="search_articles",
                    description="Search for articles using the News API /v2/everything endpoint. Find articles by keywords, sources, domains, and date ranges.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "q": {
                                "type": "string",
                                "description": "Keywords or phrases to search for in article titles and bodies."
                            },
                            "sources": {
                                "type": "string",
                                "description": "Comma-separated string of identifiers for news sources or blogs you want headlines from."
                            },
                            "domains": {
                                "type": "string",
                                "description": "Comma-separated string of domains to restrict the search to."
                            },
                            "from_date": {
                                "type": "string",
                                "description": "Start date for articles (YYYY-MM-DD format)."
                            },
                            "to_date": {
                                "type": "string",
                                "description": "End date for articles (YYYY-MM-DD format)."
                            },
                            "language": {
                                "type": "string",
                                "description": "Language code (e.g., 'en' for English, 'fr' for French)."
                            },
                            "sort_by": {
                                "type": "string",
                                "enum": ["relevancy", "popularity", "publishedAt"],
                                "description": "Sort articles by relevancy, popularity, or publication date."
                            },
                            "page_size": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 100,
                                "description": "Number of results to return per page (default: 20)."
                            },
                            "page": {
                                "type": "integer",
                                "minimum": 1,
                                "description": "Page number to retrieve (default: 1)."
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="get_top_headlines",
                    description="Get current top headlines and breaking news using the News API /v2/top-headlines endpoint.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "country": {
                                "type": "string",
                                "description": "2-letter ISO 3166-1 country code (e.g., 'us', 'gb', 'fr')."
                            },
                            "category": {
                                "type": "string",
                                "enum": ["business", "entertainment", "general", "health", "science", "sports", "technology"],
                                "description": "Category of news to retrieve."
                            },
                            "sources": {
                                "type": "string",
                                "description": "Comma-separated string of identifiers for news sources."
                            },
                            "q": {
                                "type": "string",
                                "description": "Keywords or phrases to search for in headlines."
                            },
                            "page_size": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 100,
                                "description": "Number of results to return per page (default: 20)."
                            },
                            "page": {
                                "type": "integer",
                                "minimum": 1,
                                "description": "Page number to retrieve (default: 1)."
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="get_news_sources",
                    description="Get available news sources using the News API /v2/sources endpoint.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "enum": ["business", "entertainment", "general", "health", "science", "sports", "technology"],
                                "description": "Filter sources by category."
                            },
                            "language": {
                                "type": "string",
                                "description": "Filter sources by language (e.g., 'en', 'fr')."
                            },
                            "country": {
                                "type": "string",
                                "description": "Filter sources by country (2-letter ISO code)."
                            }
                        },
                        "required": []
                    }
                )
            ]

        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict[str, Any] | None) -> list[TextContent]:
            """Handle tool calls."""
            if arguments is None:
                arguments = {}

            try:
                if name == "search_articles":
                    result = await self.api_client.search_articles(**arguments)
                elif name == "get_top_headlines":
                    result = await self.api_client.get_top_headlines(**arguments)
                elif name == "get_news_sources":
                    result = await self.api_client.get_news_sources(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")

                return [TextContent(type="text", text=result)]

            except Exception as e:
                error_msg = f"Error calling {name}: {str(e)}"
                return [TextContent(type="text", text=error_msg)]

    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="news-api-mcp-server",
                    server_version="0.1.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=None,
                        experimental_capabilities=None,
                    ),
                ),
            )


def main():
    """Main entry point for the MCP server."""
    server = NewsAPIMCPServer()
    asyncio.run(server.run())


if __name__ == "__main__":
    main()