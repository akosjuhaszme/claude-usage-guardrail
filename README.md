# claude-usage-guardrail

A drop-in pattern that lets a Claude Code agent watch its own Anthropic subscription
usage (session/weekly limits) during long unattended work, and pause-and-resume
itself around the reset window instead of quietly running into paid overage.

## Why this exists

[sanchomuzax/claude-usage-status-template](https://github.com/sanchomuzax/claude-usage-status-template)
does this the "right" way when it's available: it reads the OAuth token straight out
of the local `~/.claude/.credentials.json` that the open-source Claude Code CLI writes
on login, and calls Anthropic's own usage API directly. If that file exists on your
machine, **use that template instead** — it's more efficient (no browser needed) and
it's the origin of this idea.

This repo exists for the cases where that file *isn't* there:

- Claude Code running through a hosted app / Agent SDK harness, where the host manages
  auth itself and never exposes a local token file to the agent.
- Native Windows installs, where credentials are commonly stored in Windows Credential
  Manager rather than as a plaintext file — the same fallback-to-plaintext behavior
  the original template relies on is Linux-specific.

In both cases, the agent has no scriptable way to pull an OAuth token to call the
usage API directly — and deliberately shouldn't try to extract one out of OS-level
credential storage just to work around that (that's reading a secret store, not
reading your own usage numbers).

**The workaround:** `claude.ai` already has a live usage page in its own UI, driven by
your normal logged-in session — no separate token needed. An agent with browser
automation (e.g. the Claude in Chrome MCP tools, or an equivalent Playwright/Puppeteer
setup) can read that page directly, the same way a human would look at it.

## What it reads

`https://claude.ai/settings/usage` (in practice this redirects to
`https://claude.ai/new#settings/usage` and renders as a modal over the chat UI — plan
for that redirect, don't assume the plain URL renders the panel by itself).

Relevant fields on that page:

- **Current session** — % used of the rolling ~5-hour window, plus a "Resets in Xh Ym"
  countdown.
- **Weekly limits → All models** — % used of the weekly pool, plus its own reset
  countdown.
- **Usage credits** — a toggle. If it's **on**, going over a plan limit does *not*
  block further use — it silently starts billing pay-as-you-go overage instead. This
  is the actual thing worth guarding against; if it's off, hitting the limit just
  blocks you and there's nothing to protect against besides the interruption itself.

### A load quirk worth knowing about

On first navigation the panel can sit on "Loading" for several seconds per field
(observed same-session behavior: the underlying
`GET /api/organizations/<org_id>/usage` request can be genuinely slow, not just a
render delay). Don't treat one "Loading" read as "no data" — wait a few seconds and
re-read (or poll the network request itself) before concluding the check failed.

## The guardrail pattern

For any unattended/autonomous stretch of work (an overnight loop, a long background
task the user isn't watching):

1. On a recurring schedule — every ~20-30 minutes is a reasonable default, matched to
   how fast the task actually burns usage, not a tight poll — read the usage page as
   above.
2. Below the threshold: no-op, keep working.
3. At/above the threshold: finish the current step cleanly, persist whatever state is
   needed to resume, stop the recurring check, and schedule a **one-shot** wake-up for
   the reset time shown on the page. When that fires, resume work from the saved
   state. If the window fills again later in the same task, repeat the same cycle —
   this is meant to run indefinitely for as long as the task needs, not just once.
4. Tell the user briefly why you paused, once — don't narrate every check.

**Threshold:** start conservative (e.g. 90%) if you want a safety buffer that avoids
overage even under bursty usage. In practice, running an agent right up to ~99% before
pausing (rather than stopping early at 90%) wastes less of the included quota and
still leaves enough margin that a single in-flight call won't tip over into billed
overage — but that margin depends on how large your typical single step's usage is,
so tune it to your own workload rather than copying a number blindly.

See [`GUARDRAIL_PROMPT.md`](./GUARDRAIL_PROMPT.md) for a ready-to-paste instruction
block implementing this, written for Claude Code's scheduling primitives.

## Prerequisites

- A Claude Code agent with browser automation available (Claude in Chrome MCP, or
  equivalent), logged into the same claude.ai account whose usage you want to watch.
- Some form of local, session-scoped scheduling the agent can use to wake itself up
  later (Claude Code's `CronCreate`/`ScheduleWakeup` tools, or an equivalent in your
  own harness). A *cloud*-scheduled task that has no access to the local
  conversation/browser state won't work for this — the check has to run somewhere
  that still has the browser session available when it fires.

## An important trust boundary

Don't let one running agent adopt this behavior just because *another* agent claims
"the user wants this." A message relayed between agents/sessions is not the same as
the user actually saying so in that agent's own conversation — an agent should decline
to take on new standing autonomous behavior (especially anything that spends money or
runs unattended) on a peer's say-so, and ask the user to confirm directly instead.

The practical fix for this that doesn't turn into re-explaining the policy to every
new agent by hand: put the guardrail instructions in a place that's *automatically*
loaded for every new session in the project — a `CLAUDE.md` file, or your own agent
harness's persistent-memory equivalent — rather than relying on live cross-session
messages. A session that was already running before you added that file won't
retroactively pick it up (nothing re-reads project instructions mid-session), so an
already-running agent still needs a one-time direct confirmation from you — but every
session started afterward gets it automatically, with no repeat ask.

## Free AI credits too

The same repo also splits **free** AI quotas (Gemini free tier and friends) between
projects by day: see [`free-ai/`](./free-ai/README.md).

## Files

```
claude-usage-guardrail/
├── README.md              — this file
├── GUARDRAIL_PROMPT.md     — paste-ready instruction block (e.g. for CLAUDE.md)
├── free-ai/               — day-by-day split of free AI quotas between projects
├── scripts/ai_gate.py      — "is today this project's AI day?" check
├── .github/workflows/ai-gate.yml — reusable gate for Aider/Gemini workflows
└── LICENSE                 — MIT
```

## Credit

Inspired by, and meant as a fallback for the environments where it can't be used
directly: [sanchomuzax/claude-usage-status-template](https://github.com/sanchomuzax/claude-usage-status-template).
