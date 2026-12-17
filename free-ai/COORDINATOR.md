# Coordinator rules for free AI days

Paste into each project's standing instructions (CLAUDE.md, project memory, or the
prompt of its nightly scheduled task). Replace `<project>` with the project's id from
`schedule.yml`.

```markdown
## Free AI day (shared Gemini/Groq/OpenRouter/BazaarLink quota)

Before giving any work to a free AI agent (adding the `gemini` label, starting Aider,
assigning Copilot), check whether today is this project's AI day:

    curl -fsSL https://raw.githubusercontent.com/akosjuhaszme/claude-usage-guardrail/master/scripts/ai_gate.py \
      | python3 - <project>

- `allowed=false`: assign nothing to free AI agents today. Plan and write issues if
  useful, but leave them unlabelled. Say in the report which day is next (`next=`).
- `allowed=true`: first re-label this project's `ai-queued` issues (remove
  `ai-queued`, add `gemini`), oldest first, then new work. Mind the daily limits:
  Gemini 3.x Flash has ~20 requests/day per model, Flash-Lite ~500/day; one Aider
  task uses 5-30 requests. Keep to about 3-5 tasks per AI day.
- The project's AI day ends at 09:00 Budapest the next morning; a night run counts
  toward the day that began the previous 09:00.
- Never change schedule.yml on your own; the owner decides the split.
```
