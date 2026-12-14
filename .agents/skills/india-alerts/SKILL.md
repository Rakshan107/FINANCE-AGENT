---
name: india-alerts
description: >-
  India Price Alerts & NSE Clock. Rings on stop, target, % move, time alerts
  (like 15:15 IST MIS square-off), and NSE opening bell (9:15 AM IST). Knows
  NSE 2026-2027 holidays, preserves .NS/.BO/^ symbols, fetches free Yahoo
  quotes in INR, and writes india/prices.json for sizing and risk checks.
argument-hint: "[ticker] [price]"
---

# india-alerts

Watches NSE prices and the IST market clock (`09:15` to `15:30` IST,
`Asia/Kolkata`, NSE 2026-2027 holiday calendar). Turns `india/plan.json` into
stop, target, and `flat_by` (`15:15` IST) alerts, each ringing once.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-alerts/alerts.py clock
python .agents/skills/india-alerts/alerts.py quote RELIANCE.NS ^NSEI --write
python .agents/skills/india-alerts/alerts.py add --from-plan
python .agents/skills/india-alerts/alerts.py add --opening-bell
python .agents/skills/india-alerts/alerts.py check
python .agents/skills/india-alerts/alerts.py list
```

## Rules

- Free Yahoo quotes are delayed and unofficial: for alerts and sizing checks,
  not tick execution.
- Preserves `.NS`, `.BO`, and `^` symbols without replacing `"."` with `"-"`.
- Writes `india/prices.json`, `india/alerts.json`, and `india/state/alerts.json`.

## Safety

- Education and tooling, not financial advice.
- Alerts are information only and never place orders. Only `/india-broker` can
  initiate an order after `/india-risk` passes and you type an explicit `yes`.
