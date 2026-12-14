---
name: india-scanner
description: >-
  India Chart Scanner (NSE). Scans NSE stocks and indices (like RELIANCE.NS
  and ^NSEI) for setups: opening-range breakouts (9:15 to 9:30 AM IST), 20-day
  breakouts, bull flags, 20-day MA reclaims, and oversold bounces. Downloads
  the official NSE equity list (EQUITY_L.csv, EQ series) into
  india/universe.txt and writes india/watchlist.json for india-news and
  india-entry. Free Yahoo data, bar by bar, preserving .NS/.BO/^ symbols. Use
  when the user says "scan NSE", "scan Indian stocks", "Nifty setups",
  "opening range breakouts India", "pre-market scan India", or before
  /india-news.
argument-hint: "[universe | daily | orb] [--at HH:MM]"
---

# india-scanner

The India Chart Scanner reads free Yahoo Finance charts for NSE equities and
indices in IST (`Asia/Kolkata`, UTC+05:30, no daylight saving) and lists
charts that match a rule. A scan is a list of charts that match a rule, not a
recommendation to buy.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-scanner/scan.py universe
python .agents/skills/india-scanner/scan.py daily --symbols RELIANCE.NS,TCS.NS,^NSEI --min-price 0 --min-volume 0
python .agents/skills/india-scanner/scan.py daily
python .agents/skills/india-scanner/scan.py orb
python .agents/skills/india-scanner/scan.py orb --at 10:15
```

## Key India changes

- **Market**: NSE regular session `09:15` to `15:30` IST (`Asia/Kolkata`), with
  the 2026-2027 NSE Equity holiday calendar.
- **Tickers**: Uses Yahoo NSE symbols like `RELIANCE.NS` and `^NSEI`; never
  converts `"."` to `"-"`. `universe` fetches `EQUITY_L.csv` (`SERIES == "EQ"`).
- **Money & filters**: Defaults are ₹20+ price and 500,000+ daily shares
  (`--min-price 0 --min-volume 0` for indices like `^NSEI`).
- **Files**: Reads/writes `india/universe.txt`, `india/watchlist.json`, and
  `india/config.json` (separate from US `trader/` state).
- **Daily Setups & Chart Patterns**: `breakout_20d`, `bull_flag`, `bear_flag`,
  `reclaim_ma20`, `oversold`, `oversold_bounce`, `double_bottom`, `double_top`,
  `triple_bottom`, `triple_top`, `inv_head_shoulders`, `head_shoulders`,
  `ascending_triangle`, `descending_triangle`, `sym_triangle`, `rising_wedge`,
  `falling_wedge`, `cup_handle`, and `rectangle` (filtered optionally by
  `chart_patterns` in `india/config.json`).

## Steps & Rules

1. Run `universe` periodically to refresh `india/universe.txt`.
2. Before `09:15` IST: run `daily`. Tell the user fetched, liquid, scanned, and
   hit counts plus top setups.
3. After `09:35` IST (15-min opening range `09:15`-`09:30` plus first bar close):
   run `orb`. Hand the chosen ticker to `/india-news` and `/india-entry`.
4. Never print P&L or promise returns, never place orders, and always state how
   many symbols were scanned and the data timestamp.

## Safety

- Education and tooling, not financial advice.
- Paper trading by default (`"paper": true`).
- Nothing places an order except `/india-broker`, and only after `/india-risk`
  passes that exact order today, you type an explicit `yes` for that single
  order, and you approve the tool call.
