# jubilant-palm-tree

Personal time-management agent for Wharton + startup.

## What it does
Every day at ~6:47am ET a scheduled Claude routine runs and sends a **morning brief** (push + email) that pulls together:

| Source | How |
|---|---|
| Calendar (personal, Wharton Classes, Penn A&I, shared) | Google Calendar connector |
| Wharton assignments, exams, readings | Canvas calendar feed, already subscribed in Google Calendar |
| Email needing action | Gmail connector (Wharton inbox) |
| Startup tasks | [Startup Tasks](https://docs.google.com/spreadsheets/d/1PuOk4EHz-Epg3fre3tgrezMQNNCZgSvRfln51j09jus/edit) Google Sheet |

The agent never sends email or changes files. Its only calendar write is booking tomorrow's morning run (green events tagged `[auto: morning-brief agent]`); it never touches other events.

## Files
- `agent/morning-brief-prompt.md` — the agent's instructions (the routine uses a copy of this text; if you edit it, update the routine too).

## Using the startup tracker
Add one row per task: `Task | Area | Priority (P1/P2/P3) | Due (YYYY-MM-DD) | Status (Todo/Doing/Blocked/Done) | Est hours | Notes`.
Delete the two EXAMPLE rows once you've added real tasks.
