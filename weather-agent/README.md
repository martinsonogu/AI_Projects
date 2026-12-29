# Weather agent

A small command-line agent that checks the weather and adds calendar events, built directly on the Claude API with no agent framework. All of the code is in `weather_agent.py`, and it is meant to show how tool calling works.

The calendar is a stand-in: events are kept in memory and disappear when you quit.

## Setup

You need Python 3.10 or newer and an [Anthropic API key](https://platform.claude.com/). Weather data comes from [Open-Meteo](https://open-meteo.com/), which needs no key.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install anthropic requests
export ANTHROPIC_API_KEY=...     # Windows PowerShell: $env:ANTHROPIC_API_KEY="..."
```

## Run

```bash
python weather_agent.py
```

Type a question, or `quit` to exit. Try:

- `Will it rain in London tomorrow?`
- `If it's dry in Lagos on Saturday, add a picnic at 13:00.`

The agent prints each tool call and its result before the final answer. It remembers earlier questions until you quit. Each question uses paid API calls, usually more than one when tools are involved.

## How it works

1. Your question goes to Claude with the tool descriptions in `TOOLS`.
2. If Claude asks for a tool, the script runs the matching Python function and sends the result back.
3. If a tool fails, for example because the city is unknown, the error goes back to Claude so it can try again or explain the problem.
4. This repeats until Claude replies without asking for a tool, or until `MAX_STEPS` is reached.

Claude never runs anything itself. It only asks, and `run_agent` does the work.

| Tool | Input | Result |
| --- | --- | --- |
| `get_weather` | city, date | Maximum temperature (°C) and chance of rain, up to 14 days ahead |
| `create_event` | title, date, start time | Adds the event to the in-memory `EVENTS` list |
| `list_events` | none | Every event added since the program started |

## Make changes

- **Model or step limit:** edit `MODEL` or `MAX_STEPS` at the top of the script. `MAX_STEPS` is the most Claude calls allowed per question (default 10).
- **New tool:** write a Python function, add it to `FUNCTIONS`, and describe it in `TOOLS`. The name must match in both, and the function's parameters must match the schema. Its return value must be JSON-serializable.

## Known limitations

- City lookup uses the first match, so an ambiguous name may return the wrong place. Check the country in the printed tool result.
