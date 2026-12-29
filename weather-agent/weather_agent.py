"""Project 1, version 1: a tool-calling agent with no framework.

Setup:
    pip install anthropic requests
    export ANTHROPIC_API_KEY=...        (Windows PowerShell: $env:ANTHROPIC_API_KEY="...")
Run:
    python weather_agent.py
"""
import json
from datetime import date

import anthropic
import requests

MODEL = "claude-haiku-5-5"
MAX_STEPS = 10  # stops a confused agent from looping (and spending) forever


# --- 1. The tools: ordinary Python functions ------------------------------

EVENTS = []  # a pretend calendar; Google Calendar replaces this later


def get_weather(city, day):
    place = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=10,
    ).json()["results"][0]
    daily = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": "temperature_2m_max,precipitation_probability_max",
            "timezone": "auto",
            "start_date": day,
            "end_date": day,
        },
        timeout=10,
    ).json()["daily"]
    return {
        "city": place["name"],
        "country": place.get("country"),
        "day": day,
        "max_temp_c": daily["temperature_2m_max"][0],
        "rain_chance_percent": daily["precipitation_probability_max"][0],
    }


def create_event(title, day, time):
    event = {"title": title, "day": day, "time": time}
    EVENTS.append(event)
    return {"status": "created", "event": event}


FUNCTIONS = {"get_weather": get_weather, "create_event": create_event}


# --- 2. The schemas: all Claude ever sees of those functions --------------

TOOLS = [
    {
        "name": "get_weather",
        "description": "Get the forecast for one city on one day, up to 14 days ahead.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name only, e.g. London"},
                "day": {"type": "string", "description": "Date as YYYY-MM-DD"},
            },
            "required": ["city", "day"],
        },
    },
    {
        "name": "create_event",
        "description": "Add an event to the user's calendar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "day": {"type": "string", "description": "Date as YYYY-MM-DD"},
                "time": {"type": "string", "description": "24-hour start time as HH:MM"},
            },
            "required": ["title", "day", "time"],
        },
    },
]


# --- 3. The agent loop ----------------------------------------------------

def run_agent(client, messages):
    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=f"You are a weather and calendar assistant. Today is {date.today():%A %Y-%m-%d}.",
            tools=TOOLS,
            messages=messages,
        )
        # The API remembers nothing, so we keep the whole conversation ourselves.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")

        # Claude only ASKED for tools. Our code is what actually runs them.
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  [step {step}] {block.name}({block.input})")
                try:
                    output = FUNCTIONS[block.name](**block.input)
                    failed = False
                except Exception as error:
                    output = f"{type(error).__name__}: {error}"
                    failed = True
                print(f"           -> {output}")
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,  # matches the answer to the request
                    "content": json.dumps(output),
                    "is_error": failed,
                })
        messages.append({"role": "user", "content": results})

    return "Stopped: too many steps."


if __name__ == "__main__":
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    messages = []
    print("Ask me something (or type quit).")
    while (question := input("\nYou: ").strip()).lower() != "quit":
        if not question:
            continue
        messages.append({"role": "user", "content": question})
        print("\nAgent:", run_agent(client, messages))
