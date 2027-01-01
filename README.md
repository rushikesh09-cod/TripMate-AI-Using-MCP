# ✈️ TripMate AI — A Multi-Agent Travel Planner with MCP

🔗 **Live Demo:** https://tripmate-ai-using-mcp-1-i59f.onrender.com

An open-source AI travel planner that turns a natural-language trip request into a practical travel plan with flight suggestions, hotel ideas, weather details, and a day-by-day itinerary. The project uses a multi-agent workflow built with LangGraph, LangChain, FastAPI, and MCP tooling.

## Why This Project?

Planning a trip usually means jumping between multiple websites, tools, and spreadsheets. This project brings that flow into one experience by combining:

- a **flight-search agent**,
- a **hotel-research agent**,
- a **weather agent**,
- an **itinerary-planning agent**, and
- a **final response agent**,

all coordinated through a LangGraph workflow with MCP-based tool integrations.

## Features

- ✈️ Flight research using AviationStack
- 🏨 Hotel suggestions using Tavily search
- 🌤 Weather lookup via a custom MCP tool
- 🧠 Multi-agent orchestration with LangGraph and MCP
- 📝 Structured travel itinerary generation
- 🌐 FastAPI backend with a simple web interface
- 💾 Conversation state persistence using PostgreSQL
- ⚡ LLM-powered responses with Groq

## Tech Stack

- **Python:** 3.10+
- **Backend:** FastAPI
- **Frontend:** Jinja2 + HTML/CSS/JavaScript
- **AI & Orchestration:** LangGraph, LangChain, Groq LLMs
- **Database:** PostgreSQL
- **External APIs:** Tavily API, AviationStack API, OpenWeather API
- **MCP Integration:** `langchain-mcp-adapters` and `mcp`

## State and MCP Integration

This project integrates MCP in several places:

- **Tavily search** uses a remote MCP endpoint at `https://mcp.tavily.com/mcp/`
- **AviationStack** uses a local stdio MCP command: `uvx aviationstack-mcp`
- **Weather** is implemented with a custom local MCP server in `custom_weather_mcp_server.py`

The MCP client is defined in `mcp_client.py`, which exposes async helper functions for:

- `tavily_mcp_search`
- `aviation_mcp_call`
- `weather_mcp_search`
- `forecast_mcp_search`
- `extract_destination`

The main travel workflow in `backend.py` calls these helpers from the flight, hotel, and weather agents.

## Project Structure

```text
.
├── app.py                       # FastAPI app entry point
├── backend.py                   # LangGraph travel workflow
├── mcp_client.py                # MCP client and tool integration
├── custom_weather_mcp_server.py # Local weather MCP server
├── requirements.txt             # Python dependencies
├── static/                      # Static frontend assets
├── templates/                   # HTML templates
└── tools/                       # Flight and web search integrations
