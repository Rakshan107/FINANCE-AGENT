---
name: india-broker
description: >-
  India Order Executor (NSE). Enforces all three gates before any order:
  (1) india-risk PASS today by fingerprint, (2) user typed explicit "yes" for
  that single order, (3) user approves the broker tool call (Needs approval).
  Formats tickets in INR, supports paper mode (default) and Zerodha Kite /
  Groww MCP workflows, builds MIS square-off flatten tickets by flat_by IST, and
  logs fills to india/state/broker.json and india/portfolio.json.
argument-hint: "[order number]"
---

# india-broker

Enforces all three safety gates for Indian markets, identical in rigor to
`/trader-broker`:

1. `/india-risk` (`check.py`) passed this exact order today (fingerprint match).
2. You typed an explicit `yes` for this one order (`ticket.py approve`).
3. You approve the broker MCP tool call manually (never auto-allow order tools).

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-broker/ticket.py show
python .agents/skills/india-broker/ticket.py approve --index 1 --reply "yes"
python .agents/skills/india-broker/ticket.py fill --symbol RELIANCE.NS --side buy --qty 10 --price 1285
python .agents/skills/india-broker/ticket.py flatten --symbol RELIANCE.NS --qty 10
python .agents/skills/india-broker/ticket.py log
```

## Indian Broker Connectors & SEBI Compliance Notes

- **Zerodha Kite MCP**: `npx mcp-remote https://mcp.kite.trade/mcp` (primarily
  read-only: holdings, positions, quotes; verify exposed tools).
- **Groww MCP**: `https://mcp.groww.in/mcp` (supports stocks & F&O; selling
  delivery requires DDPI).
- **SEBI Rules (effective April 1, 2026)**: Broker API orders are subject to
  SEBI retail algo regulations (broker-issued API key, static IP, exchange algo
  ID). Check your broker's terms before automating any live execution.
- Keep `"paper": true` in `india/config.json` while testing. Never paste API
  keys into chat.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Never places orders from background/scheduled automations.
