---
name: india-entry
description: >-
  India Entry Timer (NSE). Watches an NSE setup bar by bar in IST (9:15 AM to
  3:30 PM) on 5-minute or 1-minute Yahoo bars, builds the 15-minute opening
  range (9:15 to 9:30 IST), and triggers on the first completed bar closing
  above the range high or level. Preserves .NS/.BO/^ tickers and writes
  india/entry.json for /india-exit. Long side only.
argument-hint: "[TICKER] [--setup orb|level|ema] [--interval 5m|1m] [--require-ema]"
---

# india-entry

Watches an NSE ticker bar by bar on free Yahoo 5m or 1m bars in IST
(`Asia/Kolkata`), waiting for a completed bar to CLOSE above the opening-range
high (`09:15`-`09:30` IST) or a given level. Writes `india/entry.json`.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-entry/entry.py check RELIANCE.NS
python .agents/skills/india-entry/entry.py check RELIANCE.NS --write
python .agents/skills/india-entry/entry.py check ^NSEI --setup level --level 25000
python .agents/skills/india-entry/entry.py check AXISBANK.NS --setup ema --ema 9,15 --ema-timeframes 5m,15m
python .agents/skills/india-entry/entry.py check AXISBANK.NS --require-ema
python .agents/skills/india-entry/entry.py watch RELIANCE.NS --until 15:00
python .agents/skills/india-entry/entry.py watchlist
```

## Rules

- NSE hours `09:15`-`15:30` IST; default entry window `09:30`-`15:00` IST
  (from `india/config.json`).
- Reads `indicators` (`[9, 15]`), `indicator_type` (`"EMA"`), and
  `indicator_timeframes` (`["5m", "15m"]`) from `india/config.json` (or
  `--ema`, `--ema-timeframes`, `--no-ema`), warming up over 5d bars and
  evaluating strictly closed higher-timeframe bars.
- `--setup ema` triggers on the first completed bar in the entry window with
  fresh bullish alignment (`price > EMA9 > EMA15`) across configured
  timeframes; `--require-ema` gates `orb`/`level` breakouts on that alignment.
- Only closed bars count; prices print in ₹.
- Long side only; never places an order.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Three gates apply to every order: `/india-risk` passes, you type explicit
  `yes`, and you approve the tool execution.
