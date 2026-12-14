---
name: india-risk
description: >-
  India Risk Manager (NSE). Pre-trade risk check for india/orders.json against
  rupee limits (india/config.json), NSE market hours (9:15-15:30 IST, 2026-2027
  NSE holidays), max loss per trade in INR, daily loss limit in INR, max trades
  per day, reward:risk, cash buffer, and blocked list. Writes india/state/risk.json
  with order fingerprints for /india-broker.
argument-hint: "[path to orders.json]"
---

# india-risk

Gate 1 of the three-gate order safety system. Checks every proposed order in
`india/orders.json` against `india/config.json`, `india/portfolio.json`,
`india/prices.json`, and `india/state/broker.json`. Exits are never blocked by
daily limits or entry windows.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-risk/check.py
python .agents/skills/india-risk/check.py --json
python .agents/skills/india-risk/check.py --no-write
```

## Key India rules

- Validates NSE/BSE tickers (`RELIANCE.NS`, `M&M.NS`, `BAJAJ-AUTO.NS`, `^NSEI`).
- Enforces IST entry window (`09:30`-`15:00` default) and NSE 2026-2027 holidays.
- Measures limits in INR (`max_loss_per_trade_inr`, `max_daily_loss_inr`,
  `max_order_inr`, `min_order_inr`).

## Safety

- Education and tooling, not financial advice. A PASS is a rules check, not a
  recommendation.
- Paper trading by default (`"paper": true`).
- Never places or edits orders; never bypasses `/india-broker` gates.
