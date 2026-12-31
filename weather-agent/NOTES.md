# Project 1: Weather & Calendar Assistant

## What it does
An agent that checks the weather and manages a calendar using tool calling,
written in plain Python with no framework.

## Key lessons
- Claude only asks for tools. My code runs them.
- Descriptions guide, code guarantees.
- Error messages should say what went wrong and what to do next.

## Before and after
- Unknown city: a vague error led to 2 tool calls and an unsure answer.
  A clear error led to 1 call and a clear answer.

## Interview Q&A

**Q: How did Claude know about the gym booking without calling the tool again?**
A: The model has no memory between API calls. We keep a messages list and send
the whole conversation each time, including earlier tool results, so the gym
booking was already there. The data may be out of date, so I'd check again in
code before booking.

**Q: Why do we append to messages twice per step?**
A: Each step has two halves: Claude's request to use a tool, and the result my
code sends back. The model has no memory, so both must be in the list for the
next call. Each result also has to match the request it answers, or the API
returns an error.

**Q: Why validate inputs if Claude usually gets them right?**
A: "Usually" isn't good enough when a tool changes real data. The model can get
an argument wrong, so my code checks it before anything happens. If it's invalid,
I send back a clear error so Claude can correct it. For example, my calendar
rejects a booking at 25:00.

**Q: How do you stop an agent taking an action the user didn't approve?**
A: Don't rely on the prompt. Checks belong in code, and for risky actions the
program should ask the user directly before running the tool. In my calendar
agent, code blocks clashes, but the model still controls the override, so the
next step is a real approval prompt.

## Still to improve
- The model decides when to override a clash. Next step: ask the user in code.
- All-day events don't count as clashes.
- Every event lasts one hour.
- No automated tests yet.
