---
name: india-budget
description: >-
  India Budget Manager (INR). Sizes NSE equity trades in rupees to your budget
  and max loss per trade (india/config.json) from india/plan.json, enforces cash
  buffer, position cap, max/min order in INR, and writes one whole-share bracket
  proposal to india/orders.json. Also handles "set my rules" for India.
argument-hint: "[budget in rupees]"
---

# india-budget

Sizes an NSE trade in whole shares inside your rupee limits (`india/config.json`).
Start by copying `.agents/skills/india-budget/config.example.json` to
`india/config.json` and confirming each limit in rupees (`₹`), including your
broker's MIS intraday square-off `flat_by` time (default `15:15` IST).

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-budget/size.py --write
python .agents/skills/india-budget/size.py --limit --write
python .agents/skills/india-budget/size.py --targets .agents/skills/india-budget/targets.example.json --whole-shares --prices india/prices.json
```

## Rules

- Proposals only; never places an order.
- Whole shares only; preserves `.NS` / `.BO` / `^` symbols.
- Never size money the user has not allocated for trading.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Three gates hold for every order: `/india-risk` PASS, explicit `yes`, and tool
  approval.
