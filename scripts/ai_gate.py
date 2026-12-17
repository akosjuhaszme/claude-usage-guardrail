#!/usr/bin/env python3
"""Free AI day gate: may PROJECT use the shared free AI quota right now?

Usage: ai_gate.py PROJECT [--schedule FILE_OR_URL] [--at ISO_DATETIME]

Prints key=value lines (allowed, today, owner, next) that a GitHub Actions step can
append to $GITHUB_OUTPUT. Exit code is 0 either way; read "allowed".
Fails open (allowed=true, reason=...) if the schedule cannot be read, so a broken
schedule never silently blocks all work.
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
import urllib.request
from zoneinfo import ZoneInfo

DEFAULT_SCHEDULE = ("https://raw.githubusercontent.com/akosjuhaszme/"
                    "claude-usage-guardrail/master/free-ai/schedule.yml")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def load(src):
    if src.startswith("http"):
        with urllib.request.urlopen(src, timeout=20) as r:
            text = r.read().decode("utf-8")
    else:
        with open(src, encoding="utf-8") as f:
            text = f.read()
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:  # GitHub runners always have yq
        out = subprocess.run(["yq", "-o=json", "."], input=text, capture_output=True,
                             text=True, check=True).stdout
        return json.loads(out)


def owners(cfg, day):
    """Project ids that own the AI day starting on date `day`."""
    over = cfg.get("overrides") or {}
    val = over.get(day.isoformat(), over.get(str(day)))
    if val is None:
        val = (cfg.get("week") or {}).get(DAYS[day.weekday()], "all")
    if val == "all":
        return list((cfg.get("projects") or {}).keys())
    if val in (None, "none"):
        return []
    return [val] if isinstance(val, str) else list(val)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("project")
    p.add_argument("--schedule", default=DEFAULT_SCHEDULE)
    p.add_argument("--at", help="ISO datetime to check instead of now (for tests)")
    a = p.parse_args()
    try:
        cfg = load(a.schedule)
        tz = ZoneInfo(cfg.get("timezone", "Europe/Budapest"))
        hh, mm = (int(x) for x in str(cfg.get("day_starts_at", "09:00")).split(":"))
        now = dt.datetime.fromisoformat(a.at) if a.at else dt.datetime.now(tz)
        if now.tzinfo is None:
            now = now.replace(tzinfo=tz)
        now = now.astimezone(tz)
        day = now.date()
        if (now.hour, now.minute) < (hh, mm):
            day -= dt.timedelta(days=1)
        own = owners(cfg, day)
        nxt = ""
        for i in range(1, 15):
            d = day + dt.timedelta(days=i)
            if a.project in owners(cfg, d):
                nxt = "%s %s %02d:%02d" % (d.isoformat(), DAYS[d.weekday()], hh, mm)
                break
        print("allowed=%s" % str(a.project in own).lower())
        print("today=%s %s" % (day.isoformat(), DAYS[day.weekday()]))
        print("owner=%s" % ",".join(own))
        print("next=%s" % nxt)
    except Exception as e:  # fail open
        print("allowed=true")
        print("reason=schedule unreadable: %s" % str(e).replace("\n", " ")[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
