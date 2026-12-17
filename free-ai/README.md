# Free AI day schedule

Several projects share the same free-tier AI keys (Gemini via Aider, plus the Groq,
OpenRouter and BazaarLink fallbacks). Gemini's free quota is per Google Cloud project
per day, so two projects running agents on the same day starve each other. Here each
**AI day** belongs to one project (or several, or all), set in
[`schedule.yml`](./schedule.yml).

- An AI day runs from 09:00 to 09:00 Budapest time (Gemini's daily reset is midnight
  Pacific), so night runs count toward the day that began that morning.
- Edit `schedule.yml` on GitHub to change the split; `overrides` handles one-off days
  (a deadline, a holiday). Changes apply to the next run, no other repo needs editing.
- The schedule holds only project ids. Each repo's AI workflow says which project it
  belongs to, so private repo names never appear here.

## The three pieces

1. **[`scripts/ai_gate.py`](../scripts/ai_gate.py)**: `python3 ai_gate.py <project>`
   prints `allowed=true|false`, today's owner and the project's next day. It fails
   open: if the schedule can't be read, work is allowed rather than silently blocked.
2. **[`.github/workflows/ai-gate.yml`](../.github/workflows/ai-gate.yml)**: a reusable
   workflow that runs before the Aider job. Outside the project's day it comments on
   the issue, swaps the `gemini` label for `ai-queued`, and the Aider job is skipped.
   An `ai:now` label on the issue skips the gate (manual override).
3. **Coordinators** (scheduled Claude sessions or a human) follow
   [`COORDINATOR.md`](./COORDINATOR.md): only hand out AI work on their own day, and
   start the day with the `ai-queued` issues.

Paid Claude usage is a different budget and is still guarded by the pattern in the
[main README](../README.md).
