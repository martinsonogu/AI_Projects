"""Project 1, version 1: a tool-calling agent with no framework.

Setup:
    pip install anthropic requests
    export ANTHROPIC_API_KEY=...        (Windows PowerShell: $env:ANTHROPIC_API_KEY="...")
Run:
    python weather_agent.py
"""
import json
from datetime import date, datetime, timedelta
from google_calendar import get_service
import anthropic
import requests

MODEL = "claude-haiku-5-5"
MAX_STEPS = 10  # stops a confused agent from looping (and spending) forever


# --- 1. The tools: ordinary Python functions ------------------------------


def get_weather(city, day):
    found = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=10,
    ).json()
    if not found.get("results"):
        raise ValueError(f"No place called '{city}' was found. "
            "Do not retry with the same name. "
            "Ask the user to check the spelling or give a larger nearby city.")
    place = found["results"][0]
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


def create_event(title, day, time, allow_clash=False):
    try:
        start = datetime.strptime(f"{day} {time}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError(
            f"'{day} {time}' is not a valid date and time. "
            "Use YYYY-MM-DD for the day and 24-hour HH:MM for the time, "
            "for example 2027-01-02 and 10:00."
        )
    end = start + timedelta(hours=1)
    calendar = get_service().events()

    if not allow_clash:
        found = calendar.list(
            calendarId="primary",
            timeMin=start.astimezone().isoformat(),
            timeMax=end.astimezone().isoformat(),
            singleEvents=True,
        ).execute().get("items", [])
        clashes = [e.get("summary", "(no title)") for e in found if "dateTime" in e["start"]]
        if clashes:
            raise ValueError(
                f"Not booked: clashes with {', '.join(clashes)}. "
                "Ask the user whether to pick another time or book anyway. "
                "Only set allow_clash to true if they say to book anyway."
            )

    event = calendar.insert(
        calendarId="primary",
        body={
            "summary": title,
            "start": {"dateTime": start.astimezone().isoformat()},
            "end": {"dateTime": end.astimezone().isoformat()},
        },
    ).execute()
    return {"status": "created", "title": title, "start": event["start"]["dateTime"]}

def list_events(start_day, end_day):
    start = datetime.strptime(start_day, "%Y-%m-%d")
    end = datetime.strptime(end_day, "%Y-%m-%d") + timedelta(days=1)
    found = get_service().events().list(
        calendarId="primary",
        timeMin=start.astimezone().isoformat(),
        timeMax=end.astimezone().isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=50,
    ).execute().get("items", [])
    return {"events": [
        {
            "title": e.get("summary", "(no title)"),
            "start": e["start"].get("dateTime", e["start"].get("date")),
            "end": e["end"].get("dateTime", e["end"].get("date")),
        }
        for e in found
    ]}
FUNCTIONS = {
        "get_weather": get_weather, 
        "create_event": create_event, 
        "list_events": list_events
}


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
                "allow_clash": {
                    "type": "boolean",
                    "description": "True only if the user has agreed to a double booking.",
                },
            },
            "required": ["title", "day", "time"],
        },
    },
        {
        "name": "list_events",
        "description": (
            "List the events on the user's calendar between two days, inclusive. "
            "Use it when the user asks about their schedule, and always before "
            "creating an event, to check for clashes. "
            "If there is a clash, ask the user before booking."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "start_day": {"type": "string", "description": "First day, YYYY-MM-DD"},
                "end_day": {"type": "string", "description": "Last day, YYYY-MM-DD"},
            },
            "required": ["start_day", "end_day"],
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
