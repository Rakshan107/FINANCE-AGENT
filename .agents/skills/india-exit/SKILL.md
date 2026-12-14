---
name: india-exit
description: >-
  India Exit Planner (NSE). Sets stop-loss and target in INR before entry,
  reading india/entry.json or explicit flags. Defaults to opening-range midpoint
  stop, 2R target, and flat-by 15:15 IST (before broker MIS intraday square-off).
  Writes india/plan.json for india-timemachine, india-budget, and india-alerts.
argument-hint: "[--stop or-mid|or-low|price:X|pct:X|atr:K] [--target 2R|1R|price:X]"
---

# india-exit

Sets the stop and target in rupees (₹) BEFORE entry and requires exiting
intraday positions before your broker's MIS square-off time (`flat_by` default
`15:15` IST, configurable in `india/config.json`). Writes `india/plan.json`.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-exit/exit.py plan --write
python .agents/skills/india-exit/exit.py plan --stop or-mid --target 1R --write
python .agents/skills/india-exit/exit.py plan --symbol RELIANCE.NS --entry 1285 --or-high 1282 --or-low 1272 --write
python .agents/skills/india-exit/exit.py show
```

## Rules

- Stop rounds away from entry to the paise (`0.01`); risk under 0.05% is
  refused as too tight.
- Adjust `flat_by` in `india/config.json` to match your broker's exact MIS
  auto-square-off cutoff (typically `15:15` to `15:20` IST).
- Say once that a stop is a plan, not a guarantee.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Three gates hold for every order: `/india-risk` passes, you type `yes`, and
  you approve the order tool call.
