import os
import uuid
import json
import operator
import asyncio
from datetime import date
from pathlib import Path
from typing import TypedDict, Annotated

import certifi
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=PROJECT_DIR / ".env", override=True)

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)
from langchain_groq import ChatGroq

from mcp_client import (
    tavily_mcp_search,
    aviation_mcp_call,
    extract_destination,
    forecast_mcp_search,
    weather_mcp_search,
)


def get_database_url() -> str:
    database_url = (os.getenv("DATABASE_URL") or "").strip()
    if not database_url:
        raise ValueError("DATABASE_URL is missing in .env")
    database_url = database_url.replace("sslmode=reqire", "sslmode=require")
    if "sslmode=" not in database_url:
        separator = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{separator}sslmode=require"
    return database_url


GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip()
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing in .env")

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    api_key=GROQ_API_KEY,
    temperature=0,
    max_tokens=4096,
)


def trim_text(text, max_chars: int = 1200) -> str:
    if text is None:
        return ""

    if isinstance(text, list):
        parts = []
        for item in text:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif isinstance(item, str):
                parts.append(item)
            else:
                parts.append(json.dumps(item, ensure_ascii=False))
        text = "\n".join(parts)
    elif isinstance(text, dict):
        text = str(text.get("text") or json.dumps(text, ensure_ascii=False))
    elif not isinstance(text, str):
        text = str(text)

    text = text.strip()
    return text if len(text) <= max_chars else text[:max_chars] + "\n...[truncated]"


class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    weather_results: str
    itinerary: str
    llm_calls: int


def build_grounding_prompt(role: str) -> SystemMessage:
    today_str = date.today().strftime("%A, %d %b %Y")
    return SystemMessage(
        content=(
            f"{role} Today is {today_str}. Compute weekdays directly from this date. "
            "Use only train numbers, flight numbers, travel durations, ticket prices, "
            "and distances explicitly present in the provided tool results. "
            "Do not invent return flight or train numbers or times. "
            "If an exact train number or schedule is missing from tool results, describe "
            "the route generally and tell the user to verify on IRCTC instead of guessing. "
            "Do not count overnight flights or overnight trains as hotel nights. "
            "Format every Markdown table row with the exact same number of columns as its "
            "header. Never use LaTeX math delimiters ($ or $$), and never wrap currency "
            "symbols or numbers in bold (**) or italics (*) inside Markdown table cells "
            "(write plain text like ₹1,23,000 or INR 1,23,000). Verify that hotel nights "
            "match the itinerary, every sub-item calculation equals its row subtotal, and "
            "the Total row equals the exact sum of all rows. Avoid emojis."
        )
    )


def flight_agent(state: TravelState):
    query = state["user_query"]
    flight_text = ""

    try:
        live_flights = asyncio.run(
            aviation_mcp_call("flight_arrival_departure_schedule", {"limit": 5})
        )
        raw_str = trim_text(live_flights, 1000)
        if (
            "function_access_restricted" not in raw_str
            and '"ok": false' not in raw_str
            and raw_str
        ):
            flight_text = f"Live AviationStack MCP Data:\n{raw_str}"
    except Exception:
        flight_text = ""

    tavily_flight_notes = trim_text(
        asyncio.run(
            tavily_mcp_search(f"flights airlines airfare duration trains for {query}")
        ),
        1400,
    )

    combined_flight_data = (
        f"{flight_text}\n\nRoute & Fare Notes:\n{tavily_flight_notes}"
        if flight_text
        else tavily_flight_notes
    )

    return {
        "flight_results": trim_text(combined_flight_data, 1400),
        "messages": [AIMessage(content="Flight information fetched.")],
        "llm_calls": state.get("llm_calls", 0),
    }


def hotel_agent(state: TravelState):
    query = f"Best hotels with approximate nightly prices for {state['user_query']}"
    hotel_results = asyncio.run(tavily_mcp_search(query))
    return {
        "hotel_results": trim_text(hotel_results, 1200),
        "messages": [AIMessage(content="Hotel information fetched.")],
        "llm_calls": state.get("llm_calls", 0),
    }


def weather_agent(state: TravelState):
    try:
        city = extract_destination(state["user_query"])
        weather_data = trim_text(asyncio.run(weather_mcp_search(city)), 500)
        forecast_data = trim_text(asyncio.run(forecast_mcp_search(city)), 500)
        combined_weather = (
            f"Destination: {city}\n"
            f"Current Weather:\n{weather_data}\n\n"
            f"Forecast:\n{forecast_data}"
        )
    except Exception as e:
        fallback_weather = trim_text(
            asyncio.run(
                tavily_mcp_search(
                    f"current weather and 5 day forecast for {state['user_query']}"
                )
            ),
            900,
        )
        combined_weather = f"(Weather MCP fallback: {e})\n{fallback_weather}"

    return {
        "weather_results": trim_text(combined_weather, 1000),
        "messages": [AIMessage(content="Weather information fetched.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


def final_agent(state: TravelState):
    final_prompt = f"""
Generate a complete, practical, and budget-aware travel plan for the user.

User Request:
{state['user_query']}

Flights & Transit:
{trim_text(state['flight_results'], 1400)}

Hotels:
{trim_text(state['hotel_results'], 1200)}

Weather:
{trim_text(state['weather_results'], 1000)}

Format the final answer clearly using these sections:

1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Day-by-Day Itinerary
6. Estimated Budget
7. Final Recommendations

Important:
- Be clear, concise, and practical so all 7 sections complete cleanly without truncation.
- Mention that live flight API may not provide ticket prices if pricing is unavailable.
- Include weather-based travel advice.
- In Section 6 (Estimated Budget), write all currency amounts in plain text with commas (e.g., INR 33,200 or ₹33,200). Do NOT use **bold**, *italics*, or $ math formatting inside table cells.
- Double-check that the number of hotel nights matches the itinerary and that the Total row is the exact mathematical sum of every line item above it.
"""

    response = llm.invoke([
        build_grounding_prompt("You are a professional AI travel booking assistant."),
        HumanMessage(content=final_prompt),
    ])

    return {
        "itinerary": response.content,
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


graph = StateGraph(TravelState)
graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("weather_agent", weather_agent)
graph.add_node("final_agent", final_agent)

graph.add_edge(START, "flight_agent")
graph.add_edge("flight_agent", "hotel_agent")
graph.add_edge("hotel_agent", "weather_agent")
graph.add_edge("weather_agent", "final_agent")
graph.add_edge("final_agent", END)

DATABASE_URL = get_database_url()
_conn = psycopg.connect(DATABASE_URL, autocommit=True, row_factory=dict_row)
checkpointer = PostgresSaver(_conn)
checkpointer.setup()
travel_graph = graph.compile(checkpointer=checkpointer)


def run_travel_agent(user_input: str, thread_id: str | None = None):
    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    config = {"configurable": {"thread_id": thread_id}}

    result = travel_graph.invoke(
        {
            "messages": [HumanMessage(content=user_input)],
            "user_query": user_input,
            "flight_results": "",
            "hotel_results": "",
            "weather_results": "",
            "itinerary": "",
            "llm_calls": 0,
        },
        config=config,
    )

    final_answer = result["messages"][-1].content

    return {
        "thread_id": thread_id,
        "answer": final_answer,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "weather_results": result.get("weather_results", ""),
        "itinerary": result.get("itinerary", ""),
        "llm_calls": result.get("llm_calls", 0),
    }
