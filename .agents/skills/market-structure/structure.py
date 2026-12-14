#!/usr/bin/env python3
"""Multi-timeframe market structure analyzer (4H, 1H, 15m) for market-structure.
Standard library only. Reads free delayed Yahoo Finance chart JSON.

    python structure.py GC=F BTC-USD
    python structure.py GC=F BTC-USD --json
"""

import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

_SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SKILLS_DIR not in sys.path:
    sys.path.insert(0, _SKILLS_DIR)
from chart_patterns import CHART_PATTERN_LABELS, detect_chart_patterns  # noqa: E402

UA = "Mozilla/5.0 (compatible; day-trader-skill/2.0; +https://github.com/Jakeschincariol/day-trader-skill)"
HOSTS = ("query2", "query1")
PAUSE = 0.3
BACKOFF = 3.0
IST_DELTA = datetime.timedelta(hours=5, minutes=30)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


class StructError(Exception):
    pass


def to_ist(ts):
    utc = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=int(ts))
    return utc + IST_DELTA


def fetch_chart(sym, rng, interval):
    qs = urllib.parse.quote(sym.upper(), safe=".")
    last = "no response"
    for host in HOSTS:
        url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{qs}?range={rng}&interval={interval}"
        for attempt in (0, 1):
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return json.loads(r.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}"
                try:
                    e.close()
                except Exception:
                    pass
                if e.code == 429 and attempt == 0:
                    time.sleep(BACKOFF)
                    continue
                if e.code == 429 or e.code >= 500:
                    break
                raise StructError(f"Yahoo answered {last} for {sym} ({interval})")
            except (urllib.error.URLError, OSError) as e:
                last = str(getattr(e, "reason", e))
                break
    raise StructError(f"Yahoo did not answer for {sym} ({interval}): {last}")


def parse_bars(doc, sym, step_sec):
    chart = (doc or {}).get("chart") or {}
    res = chart.get("result")
    if not res:
        err = chart.get("error") or {}
        raise StructError(f"No data for {sym}: {err.get('description', 'unknown symbol')}")
    r = res[0]
    meta = r.get("meta") or {}
    stamps = r.get("timestamp") or []
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0] or {}
    opens, highs, lows, closes, vols = [q.get(k) or [] for k in ("open", "high", "low", "close", "volume")]
    rmt = meta.get("regularMarketTime")
    reg_end = ((meta.get("currentTradingPeriod") or {}).get("regular") or {}).get("end")
    # 1h cash-equity bars open on :15/:30/:45 depending on exchange (NYSE :30, NSE :45)
    grid = 900 if step_sec == 3600 else step_sec
    raw = []
    for i, ts in enumerate(stamps):
        if ts is None:
            continue
        o = opens[i] if i < len(opens) else None
        h = highs[i] if i < len(highs) else None
        l = lows[i] if i < len(lows) else None
        c = closes[i] if i < len(closes) else None
        v = vols[i] if i < len(vols) else 0
        if None in (o, h, l, c):
            continue
        ts = int(ts)
        if ts % grid:
            continue
        bar_end = ts + step_sec
        if reg_end and ts < int(reg_end) < bar_end:
            bar_end = int(reg_end)
        if rmt and bar_end > int(rmt) + 5:
            # Keep only closed bars when regularMarketTime is available
            continue
        raw.append({"t": ts, "o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": float(v or 0)})
    raw.sort(key=lambda b: b["t"])
    bars = []
    for b in raw:
        # Drop Yahoo's zero-range, zero-volume closing-print snapshot emitted after a partial 1h bar
        if (step_sec == 3600 and bars and b["t"] - bars[-1]["t"] < step_sec
                and b["v"] == 0 and b["o"] == b["h"] == b["l"] == b["c"]):
            continue
        bars.append(b)
    return meta, bars


def resample_4h(bars_1h):
    buckets = {}
    for b in bars_1h:
        bucket = (b["t"] // 14400) * 14400
        if bucket not in buckets:
            buckets[bucket] = {"t": bucket, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
        else:
            cur = buckets[bucket]
            cur["h"] = max(cur["h"], b["h"])
            cur["l"] = min(cur["l"], b["l"])
            cur["c"] = b["c"]
            cur["v"] += b["v"]
    return [buckets[k] for k in sorted(buckets)]


def sma(vals, n):
    if len(vals) < n:
        return None
    return sum(vals[-n:]) / float(n)


def ema(vals, n):
    """Standard exponential moving average seeded by the first n-bar SMA."""
    if len(vals) < n:
        return None
    k = 2.0 / (n + 1)
    val = sum(vals[:n]) / float(n)
    for v in vals[n:]:
        val = (v - val) * k + val
    return val


def ema_pair(bars, fast=9, slow=15):
    """Return EMA(fast), EMA(slow), last close, and alignment bias for a bar series."""
    closes = [b["c"] for b in bars]
    last = closes[-1] if closes else None
    ef = ema(closes, fast)
    es = ema(closes, slow)
    if ef is None or es is None or last is None:
        bias = f"Insufficient bars for EMA{fast}/EMA{slow}"
    elif ef > es and last > ef:
        bias = f"Bullish (price > EMA{fast} > EMA{slow})"
    elif ef < es and last < ef:
        bias = f"Bearish (price < EMA{fast} < EMA{slow})"
    elif ef > es:
        bias = f"Bullish cross (EMA{fast} > EMA{slow}, price <= EMA{fast})"
    elif ef < es:
        bias = f"Bearish cross (EMA{fast} < EMA{slow}, price >= EMA{fast})"
    else:
        bias = f"Flat (EMA{fast} == EMA{slow})"
    return {
        "bars": len(bars),
        "last_close": round(last, 2) if last is not None else None,
        f"ema{fast}": round(ef, 2) if ef is not None else None,
        f"ema{slow}": round(es, 2) if es is not None else None,
        "ema_bias": bias,
    }


def rsi(closes, n=14):
    if len(closes) < n + 1:
        return None
    gains = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, len(closes))]
    losses = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, len(closes))]
    ag = sum(gains[:n]) / n
    al = sum(losses[:n]) / n
    for i in range(n, len(gains)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
    return 100.0 - 100.0 / (1.0 + ag / al) if al else 100.0


def find_swings(bars, wing=2):
    highs, lows = [], []
    n = len(bars)
    for i in range(wing, n - wing):
        hi = bars[i]["h"]
        lo = bars[i]["l"]
        if all(hi >= bars[j]["h"] for j in range(i - wing, i + wing + 1) if j != i) and (
            any(hi > bars[j]["h"] for j in range(i - wing, i + wing + 1) if j != i)
        ):
            highs.append({"t": bars[i]["t"], "price": round(hi, 2)})
        if all(lo <= bars[j]["l"] for j in range(i - wing, i + wing + 1) if j != i) and (
            any(lo < bars[j]["l"] for j in range(i - wing, i + wing + 1) if j != i)
        ):
            lows.append({"t": bars[i]["t"], "price": round(lo, 2)})
    return highs, lows


def classify_structure(bars, wing=2, pattern_window=80):
    closes = [b["c"] for b in bars]
    last = closes[-1] if closes else None
    ma20 = sma(closes, 20)
    ma50 = sma(closes, 50)
    r = rsi(closes, 14)
    sh, sl = find_swings(bars, wing=wing)
    win = bars[-pattern_window:] if bars else []
    pats = detect_chart_patterns(
        [b["c"] for b in win],
        highs=[b["h"] for b in win],
        lows=[b["l"] for b in win],
        wing=wing,
        include_bull_flag=True,
    )
    pat_labels = ["bull flag" if p == "bull_flag" else CHART_PATTERN_LABELS.get(p, p) for p in pats]
    hh = len(sh) >= 2 and sh[-1]["price"] > sh[-2]["price"]
    lh = len(sh) >= 2 and sh[-1]["price"] < sh[-2]["price"]
    hl = len(sl) >= 2 and sl[-1]["price"] > sl[-2]["price"]
    ll = len(sl) >= 2 and sl[-1]["price"] < sl[-2]["price"]
    if hh and hl:
        structure = "Bullish (HH + HL)"
    elif lh and ll:
        structure = "Bearish (LH + LL)"
    elif hh and ll:
        structure = "Expanding / Volatile (HH + LL)"
    elif lh and hl:
        structure = "Consolidating / Triangle (LH + HL)"
    else:
        structure = "Range / Mixed"
    if ma20 and ma50 and last is not None:
        if last > ma20 > ma50:
            ma_bias = "Bullish (price > MA20 > MA50)"
        elif last < ma20 < ma50:
            ma_bias = "Bearish (price < MA20 < MA50)"
        elif last > ma20:
            ma_bias = "Short-term above MA20 (mixed vs MA50)"
        else:
            ma_bias = "Short-term below MA20 (mixed vs MA50)"
    else:
        ma_bias = "Insufficient bars for MA20/MA50"
    return {
        "bars": len(bars),
        "last_close": round(last, 2) if last is not None else None,
        "ma20": round(ma20, 2) if ma20 is not None else None,
        "ma50": round(ma50, 2) if ma50 is not None else None,
        "ma_bias": ma_bias,
        "rsi14": round(r, 1) if r is not None else None,
        "structure": structure,
        "last_swing_high": sh[-1] if sh else None,
        "prev_swing_high": sh[-2] if len(sh) >= 2 else None,
        "last_swing_low": sl[-1] if sl else None,
        "prev_swing_low": sl[-2] if len(sl) >= 2 else None,
        "patterns": pats,
        "pattern_labels": pat_labels,
    }


def _distinct_levels(levels, price, above=True, max_n=3, min_gap_pct=0.001):
    filtered = sorted({round(x["price"], 2) for x in levels if (x["price"] > price if above else x["price"] < price)}, reverse=not above)
    out = []
    for lvl in filtered:
        if not out or abs(lvl - out[-1]) / max(price, 1e-9) >= min_gap_pct:
            out.append(lvl)
        if len(out) >= max_n:
            break
    return out


def levels_15m(bars_15m, price):
    sh, sl = find_swings(bars_15m, wing=3)
    res_levels = _distinct_levels(sh, price, above=True)
    sup_levels = _distinct_levels(sl, price, above=False)
    last_24h = bars_15m[-96:] if len(bars_15m) >= 96 else bars_15m
    prev_24h = bars_15m[-192:-96] if len(bars_15m) >= 192 else []
    hi_24h = round(max(b["h"] for b in last_24h), 2) if last_24h else None
    lo_24h = round(min(b["l"] for b in last_24h), 2) if last_24h else None
    hi_prev = round(max(b["h"] for b in prev_24h), 2) if prev_24h else None
    lo_prev = round(min(b["l"] for b in prev_24h), 2) if prev_24h else None
    return {
        "bars": len(bars_15m),
        "resistance_15m": res_levels,
        "support_15m": sup_levels,
        "high_24h": hi_24h,
        "low_24h": lo_24h,
        "prev_24h_high": hi_prev,
        "prev_24h_low": lo_prev,
    }


def analyze(sym):
    d1h = fetch_chart(sym, "60d", "1h")
    time.sleep(PAUSE)
    d15m = fetch_chart(sym, "5d", "15m")
    time.sleep(PAUSE)
    d5m = fetch_chart(sym, "5d", "5m")
    meta, bars_1h = parse_bars(d1h, sym, 3600)
    meta15, bars_15m = parse_bars(d15m, sym, 900)
    meta5, bars_5m = parse_bars(d5m, sym, 300)
    bars_4h = resample_4h(bars_1h)
    last_close = bars_5m[-1]["c"] if bars_5m else (bars_15m[-1]["c"] if bars_15m else bars_1h[-1]["c"])
    price = float(meta5.get("regularMarketPrice") or meta15.get("regularMarketPrice") or meta.get("regularMarketPrice") or last_close)
    prev = meta5.get("previousClose") or meta15.get("previousClose") or meta.get("previousClose")
    chg_pct = round((price / float(prev) - 1.0) * 100.0, 2) if prev else None
    rmt = meta5.get("regularMarketTime") or meta15.get("regularMarketTime") or meta.get("regularMarketTime")
    return {
        "symbol": sym.upper(),
        "currency": meta.get("currency") or "USD",
        "price": round(price, 2),
        "prev_close": round(float(prev), 2) if prev else None,
        "change_pct": chg_pct,
        "as_of_ist": to_ist(rmt).strftime("%Y-%m-%d %H:%M IST") if rmt else None,
        "tf_4h": classify_structure(bars_4h, wing=2, pattern_window=65),
        "tf_1h": classify_structure(bars_1h[-240:], wing=3, pattern_window=80),
        "tf_15m": levels_15m(bars_15m, price),
        "ema_5m": ema_pair(bars_5m, 9, 15),
        "ema_15m": ema_pair(bars_15m, 9, 15),
    }


def fmt_tf(label, tf):
    sh = tf["last_swing_high"]["price"] if tf["last_swing_high"] else None
    sl = tf["last_swing_low"]["price"] if tf["last_swing_low"] else None
    psh = tf["prev_swing_high"]["price"] if tf["prev_swing_high"] else None
    psl = tf["prev_swing_low"]["price"] if tf["prev_swing_low"] else None
    return (
        f"  {label}: {tf['structure']} | {tf['ma_bias']}\n"
        f"        MA20={tf['ma20']}  MA50={tf['ma50']}  RSI14={tf['rsi14']}\n"
        f"        Swing Highs: {psh} -> {sh} | Swing Lows: {psl} -> {sl}\n"
        f"        Patterns: {', '.join(tf.get('pattern_labels') or []) or 'none'}"
    )


def render(res):
    chg = f"{res['change_pct']:+.2f}% vs prev {res['prev_close']:,.2f}" if res["change_pct"] is not None else ""
    lines = [
        f"{res['symbol']}  {res['currency']} {res['price']:,.2f}  ({chg})  [{res['as_of_ist']}]",
        fmt_tf("4H", res["tf_4h"]),
        fmt_tf("1H", res["tf_1h"]),
    ]
    m15 = res["tf_15m"]
    e5 = res["ema_5m"]
    e15 = res["ema_15m"]
    lines.append(
        f"  15m Key Levels (last {m15['bars']} bars):\n"
        f"        Overhead Resistance: {', '.join(str(x) for x in m15['resistance_15m']) or 'none in 5d'}\n"
        f"        Downside Support:    {', '.join(str(x) for x in m15['support_15m']) or 'none in 5d'}\n"
        f"        Recent 24h Range:    {m15['low_24h']} to {m15['high_24h']}"
        + (f"  (Prev 24h: {m15['prev_24h_low']} to {m15['prev_24h_high']})" if m15["prev_24h_low"] else "")
    )
    lines.append(
        f"  5m  EMA(9,15): {e5['ema_bias']} (EMA9={e5['ema9']}, EMA15={e5['ema15']}, bars={e5['bars']})\n"
        f"  15m EMA(9,15): {e15['ema_bias']} (EMA9={e15['ema9']}, EMA15={e15['ema15']}, bars={e15['bars']})"
    )
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Multi-timeframe (4H, 1H, 15m) trend and key-level analysis.")
    ap.add_argument("symbols", nargs="*", default=["GC=F", "BTC-USD"], help="Yahoo symbols (default: GC=F BTC-USD)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    results, errors = [], []
    for i, sym in enumerate(a.symbols):
        if i:
            time.sleep(PAUSE)
        try:
            results.append(analyze(sym))
        except StructError as e:
            errors.append(str(e))
    if a.json:
        print(json.dumps({"results": results, "errors": errors}, indent=2))
    else:
        for r in results:
            print(render(r))
            print()
        for e in errors:
            print("error:", e, file=sys.stderr)
        print("Yahoo delayed quotes/bars for informational analysis only. Not financial advice.")
    return 0 if results and not errors else 1


if __name__ == "__main__":
    sys.exit(main())
