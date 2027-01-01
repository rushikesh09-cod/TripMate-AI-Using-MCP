# ✈️ TripMate AI — A Multi-Agent Travel Planner with LangGraph & MCP

🔗 **Live Demo:** [https://tripmate-ai-using-mcp-0qpg.onrender.com](https://tripmate-ai-using-mcp-0qpg.onrender.com)

An open-source AI travel planner that turns a natural-language trip request into a practical travel plan with flight suggestions, hotel ideas, and a day-by-day itinerary. The project uses a multi-agent workflow built with LangGraph, LangChain, FastAPI, and Model Context Protocol (MCP) tools.

## Why This Project?

Planning a trip usually means jumping between multiple websites, tools, and spreadsheets. This project brings that flow into one experience by combining:

- a **flight-search agent**,
- a **hotel-research agent**,
- an **itinerary-planning agent**, and
- a **final response agent**,

all coordinated through a LangGraph workflow.

## Features

- ✈️ Flight research using AviationStack (via MCP)
- 🏨 Hotel suggestions using Tavily search (via MCP)
- 🧠 Multi-agent orchestration with LangGraph
- 📝 Structured travel itinerary generation with PDF export
- 🌐 FastAPI backend with an interactive web interface
- 💾 Conversation state persistence using PostgreSQL
- ⚡ LLM-powered responses with Groq

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, Jinja2
- **Frontend:** HTML, CSS, JavaScript
- **AI & Orchestration:** LangGraph, LangChain, Groq LLMs, MCP (Model Context Protocol)
- **Database:** PostgreSQL
- **External APIs:** Tavily API, AviationStack API

## Project Structure

```text
.
├── app.py                # FastAPI app entry point
├── backend.py            # LangGraph travel workflow
├── requirements.txt      # Python dependencies
├── static/               # Static frontend assets
├── templates/            # HTML templates
└── tools/                # MCP servers, flight, and web search integrations
