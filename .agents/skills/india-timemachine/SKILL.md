---
name: india-timemachine
description: >-
  India Time Machine (NSE). Replays an NSE day-trade plan 10,000 times from the
  stock's own 5-minute bars over the past 60 days (IST 9:15-15:15/15:30), plus
  re-runs the same rule across every real past session. Outputs honest odds
  and verdict before risking rupees, then hands off to /india-budget.
argument-hint: "[path to plan.json, or TICKER]"
---

# india-timemachine

Simulates the rest of the NSE session 10,000 times (seed 19) using the stock's
own 5-minute bars over the last 60 days and replays the rule on real past
sessions. Defaults `--until` to `plan.flat_by` (`15:15` IST, NSE MIS intraday
cutoff), where Yahoo Finance retains complete bars (`09:15`-`15:15`) across ~59
sessions even when the last 10 minutes (`15:20`-`15:25`) are dropped.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-timemachine/timemachine.py run --write
python .agents/skills/india-timemachine/timemachine.py run --symbol RELIANCE.NS --date 2026-12-11 --entry 1285 --stop 1277 --target 1293 --entry-time "10:15 AM"
python .agents/skills/india-timemachine/timemachine.py chart --from india/timemachine.json
```

## Rules

- Always state the seed (`19` default) and say it is a 60-day simulation, not a
  prediction.
- Report target first, stop first, neither, median/5-95 close, average R, real
  history, and the tool's exact verdict.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Three gates apply to every order: `/india-risk` PASS, explicit `yes`, and tool
  approval.
