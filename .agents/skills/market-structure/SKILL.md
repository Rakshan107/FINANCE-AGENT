---
name: market-structure
description: >-
  Multi-timeframe trend and market structure analyzer for Gold (GC=F), Bitcoin
  (BTC-USD), or any ticker on Yahoo Finance. Reads 4H (resampled from 60d 1H),
  1H, 15m, and 5m bars to report current price, MA20/MA50 alignment, RSI14,
  HH/HL vs LH/LL swing structure, 15m support/resistance key levels, and 5m/15m
  EMA(9, 15) alignment. Use when the user asks for "gold and btc trend", "4h and
  1h structure", "15m key levels", or market structure analysis.
argument-hint: "[symbols...]"
---

# market-structure

Reports multi-timeframe price, trend, swing structure (`4H`, `1H`), chart patterns
(`bull_flag`, `bear_flag`, `double_bottom`, `double_top`, `triple_bottom`,
`triple_top`, `inv_head_shoulders`, `head_shoulders`, `ascending_triangle`,
`descending_triangle`, `sym_triangle`, `rising_wedge`, `falling_wedge`,
`cup_handle`, `rectangle`), key levels (`15m`), and `EMA(9, 15)` alignment
(`5m`, `15m`) from free delayed Yahoo Finance bars.

Run from the workspace root (`d:\NEW`) using Python 3:

```bash
python .agents/skills/market-structure/structure.py GC=F BTC-USD
python .agents/skills/market-structure/structure.py GC=F BTC-USD --json
```

## Rules & Safety

- Quotes and bars are free, delayed Yahoo Finance data; never claim live ticks.
- Report observed levels, swing highs/lows, MAs, and RSI as facts; never
  promise price direction or give financial advice.
- Never place orders; only `/trader-broker` or `/india-broker` can initiate an
  order after risk check and explicit user `yes`.
