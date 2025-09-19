#!/usr/bin/env python3
"""Main entry point for News API MCP Server - required by Dedalus platform."""

import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from news_mcp.server import main

if __name__ == "__main__":
    main()