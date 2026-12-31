# Weather & Calendar Agent

An AI agent that checks the weather and manages a real Google Calendar.
Built in plain Python with the Claude API, without an agent framework.

## Example
> **You:** Book "Agent test" on 14 January at 8pm.
>
> **Agent:** There's already an event at that time. Do you still want me to
> book it, or would you prefer a different time?

## How it works
1. Claude reads the request and asks for a tool.
2. My code runs the tool and sends back the result.
3. This repeats until Claude can answer, up to 10 steps.

Tools: `get_weather`, `list_events`, `create_event`

## Design decisions
- **No framework**, so I could learn how the agent loop works.
- **Clear error messages.** For an unknown city, a better message cut
  2 tool calls to 1 in my test.
- **Rules in code, not just prompts.** Invalid dates and clashes are blocked
  before anything reaches the calendar.
- **Limited access.** The app can only view and edit calendar events.

## Run it
1. `pip install -r requirements.txt`
2. Set `ANTHROPIC_API_KEY`.
3. Create a Google OAuth desktop client with the Calendar API enabled, and save
   it as `credentials.json`.
4. `python weather_agent.py`

## Known limits
- Every event lasts one hour.
- The model decides when to override a clash. Next step: ask the user in code.
- No automated tests yet.
