---
name: india-news
description: >-
  India News Monitor. Tracks Yahoo Finance headlines and intraday price moves
  vs previous close in IST (Asia/Kolkata) for NSE stocks and indices (like
  RELIANCE.NS, TCS.NS, ^NSEI). Skips US SEC EDGAR filings. Shows only unseen
  items newest first and flags MOVING stocks (>= 3%). Use when the user asks
  for news on Indian stocks, Nifty headlines, or after /india-scanner.
argument-hint: "[tickers]"
---

# india-news

Tracks Yahoo Finance RSS headlines and today's price move vs yesterday's close
in IST (`Asia/Kolkata`) for your NSE watchlist (`india/watchlist.json`),
planned trade (`india/plan.json`), or holdings (`india/portfolio.json`).
US SEC EDGAR filings are skipped for India.

Run commands from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/india-news/news.py
python .agents/skills/india-news/news.py --tickers RELIANCE.NS TCS.NS ^NSEI --hours 48
python .agents/skills/india-news/news.py --tickers ^NSEI --all
```

## Rules

- Headlines are leads, not facts; verify before acting.
- Preserves `.NS`, `.BO`, and `^` tickers without converting `"."` to `"-"`.
- Stores seen items in `india/state/news.json`.
- Never trades on news and never predicts prices.

## Safety

Education and tooling, not financial advice. Only `/india-broker` can initiate
an order after `/india-risk` passes and you type an explicit `yes`.
