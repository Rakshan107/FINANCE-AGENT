"""Shared EMA indicator calculation and multi-timeframe alignment helpers.

Standard library only. Used by trader-entry and india-entry so US and India
entry timers evaluate config-driven EMA pairs (such as [9, 15] on 5m and 15m)
uniformly and causally.
"""

TF_SECONDS = {"1m": 60, "5m": 300, "15m": 900}


def parse_indicator_spec(cfg, cli_ema=None, cli_timeframes=None, no_ema=False):
    """Return normalized EMA config dict or None if disabled/unconfigured."""
    if no_ema:
        return None
    if cli_ema:
        parts = [p.strip() for p in str(cli_ema).split(",") if p.strip()]
        try:
            periods = [int(p) for p in parts]
        except ValueError:
            raise ValueError("--ema wants two integers like 9,15, not %r" % cli_ema)
        ind_type = "EMA"
    else:
        raw_periods = (cfg or {}).get("indicators")
        if not raw_periods:
            return None
        ind_type = str((cfg or {}).get("indicator_type") or "EMA").strip().upper()
        if ind_type != "EMA":
            raise ValueError("unsupported indicator_type %r: entry supports EMA" % ind_type)
        try:
            periods = [int(p) for p in raw_periods]
        except (TypeError, ValueError):
            raise ValueError("config indicators must be two positive integers like [9, 15]")
    if len(periods) != 2 or periods[0] <= 0 or periods[1] <= 0 or periods[0] == periods[1]:
        raise ValueError("EMA indicators require two distinct positive periods like [9, 15]")
    fast, slow = min(periods), max(periods)

    raw_tfs = cli_timeframes.split(",") if cli_timeframes else ((cfg or {}).get("indicator_timeframes") or ["5m", "15m"])
    if isinstance(raw_tfs, str):
        raw_tfs = [raw_tfs]
    tfs = []
    for tf in raw_tfs:
        s = str(tf).strip().lower()
        if not s:
            continue
        if s not in TF_SECONDS:
            raise ValueError("unsupported indicator timeframe %r (choose from 1m, 5m, 15m)" % tf)
        if s not in tfs:
            tfs.append(s)
    if not tfs:
        tfs = ["5m", "15m"]
    return {"type": ind_type, "fast": fast, "slow": slow, "timeframes": tfs}


def ema_series(closes, n):
    """Causal rolling EMA seeded by the first n-bar SMA. Returns None until index n-1."""
    out = [None] * len(closes)
    if n <= 0 or len(closes) < n:
        return out
    k = 2.0 / (n + 1)
    val = sum(closes[:n]) / float(n)
    out[n - 1] = val
    for i in range(n, len(closes)):
        val = (closes[i] - val) * k + val
        out[i] = val
    return out


def resample_closed_bars(bars, step_sec, cutoff_ts=None):
    """Resample sorted on-grid bars into completed buckets of `step_sec` up to `cutoff_ts`."""
    buckets = {}
    for b in bars:
        t = b["t"]
        bucket = (t // step_sec) * step_sec
        if cutoff_ts is not None and bucket + step_sec > cutoff_ts:
            continue
        cur = buckets.get(bucket)
        if cur is None:
            buckets[bucket] = {
                "t": bucket,
                "o": b["o"],
                "h": b["h"],
                "l": b["l"],
                "c": b["c"],
                "v": b.get("v", 0),
            }
        else:
            cur["h"] = max(cur["h"], b["h"])
            cur["l"] = min(cur["l"], b["l"])
            cur["c"] = b["c"]
            cur["v"] += b.get("v", 0)
    return [buckets[k] for k in sorted(buckets)]


def classify_ema(last_close, ef, es, fast=9, slow=15):
    """Return (bias_label, aligned_bullish) matching market-structure semantics."""
    if ef is None or es is None or last_close is None:
        return "Insufficient bars for EMA%d/EMA%d" % (fast, slow), False
    if ef > es and last_close > ef:
        return "Bullish (price > EMA%d > EMA%d)" % (fast, slow), True
    if ef < es and last_close < ef:
        return "Bearish (price < EMA%d < EMA%d)" % (fast, slow), False
    if ef > es:
        return "Bullish cross (EMA%d > EMA%d, price <= EMA%d)" % (fast, slow, fast), False
    if ef < es:
        return "Bearish cross (EMA%d < EMA%d, price >= EMA%d)" % (fast, slow, fast), False
    return "Flat (EMA%d == EMA%d)" % (fast, slow), False


def _r2(x):
    return None if x is None else round(float(x), 2) + 0.0


def _tf_row(fast, slow, tf, st, idx, format_ts=None):
    """Build one timeframe's EMA status dictionary from precomputed state `st` at index `idx`."""
    if st["unavailable"]:
        return {
            "bars": 0,
            "last_close": None,
            "ema%d" % fast: None,
            "ema%d" % slow: None,
            "bias": "Requires %s bars" % tf,
            "aligned_bullish": False,
        }
    if idx < 0:
        bias, _ = classify_ema(None, None, None, fast, slow)
        return {
            "bars": 0,
            "last_close": None,
            "ema%d" % fast: None,
            "ema%d" % slow: None,
            "bias": bias,
            "aligned_bullish": False,
        }
    b = st["bars"][idx]
    ef, es = st["fast"][idx], st["slow"][idx]
    bias, bull = classify_ema(b["c"], ef, es, fast, slow)
    row = {
        "bars": idx + 1,
        "last_close": _r2(b["c"]),
        "ema%d" % fast: _r2(ef),
        "ema%d" % slow: _r2(es),
        "bias": bias,
        "aligned_bullish": bull,
    }
    if format_ts is not None:
        row["bar_start"] = format_ts(b["t"])
    return row


def _combine_snapshot(states, spec, indices, format_ts=None):
    fast, slow = spec["fast"], spec["slow"]
    by_tf = {}
    all_bull = True
    any_valid = False
    for tf in spec["timeframes"]:
        st = states[tf]
        idx = indices[tf]
        row = _tf_row(fast, slow, tf, st, idx, format_ts=format_ts)
        if not st["unavailable"] and idx >= 0:
            any_valid = True
        if not row["aligned_bullish"]:
            all_bull = False
        by_tf[tf] = row
    return {
        "type": spec["type"],
        "periods": [fast, slow],
        "timeframes": by_tf,
        "all_bullish": bool(any_valid and all_bull),
    }


def build_tf_states(history_bars, base_step, spec, cutoff_ts=None):
    """Precompute closed-bar EMA series for each configured timeframe up to `cutoff_ts`."""
    fast, slow = spec["fast"], spec["slow"]
    states = {}
    for tf in spec["timeframes"]:
        step = TF_SECONDS[tf]
        if step < base_step:
            states[tf] = {"step": step, "unavailable": True, "bars": [], "fast": [], "slow": []}
            continue
        tf_bars = resample_closed_bars(history_bars, step, cutoff_ts=cutoff_ts)
        closes = [b["c"] for b in tf_bars]
        states[tf] = {
            "step": step,
            "unavailable": False,
            "bars": tf_bars,
            "fast": ema_series(closes, fast),
            "slow": ema_series(closes, slow),
        }
    return states


def snapshot_at(states, spec, at_ts, format_ts=None):
    """Causal multi-timeframe EMA snapshot at `at_ts` (uses only bars closed <= `at_ts`)."""
    indices = {}
    for tf in spec["timeframes"]:
        st = states[tf]
        idx = -1
        if not st["unavailable"]:
            step = st["step"]
            for i, b in enumerate(st["bars"]):
                if b["t"] + step <= at_ts:
                    idx = i
                else:
                    break
        indices[tf] = idx
    return _combine_snapshot(states, spec, indices, format_ts=format_ts)


def evaluate_bar_series(history_bars, day_bars, base_step, spec, format_ts=None):
    """Causal per-bar EMA alignment & fresh transition flags for `day_bars` in O(N) time."""
    fast, slow = spec["fast"], spec["slow"]
    states = build_tf_states(history_bars, base_step, spec)
    base_tf = next((tf for tf, st in states.items() if st["step"] == base_step), None)
    if base_tf is None:
        base_closes = [b["c"] for b in history_bars]
        base_fast = ema_series(base_closes, fast)
        base_slow = ema_series(base_closes, slow)
        base_bars = history_bars
    else:
        base_bars = states[base_tf]["bars"]
        base_fast = states[base_tf]["fast"]
        base_slow = states[base_tf]["slow"]

    base_idx_by_t = {b["t"]: i for i, b in enumerate(base_bars)}
    ptrs = {tf: -1 for tf in spec["timeframes"]}
    results = {}

    day_start_ts = day_bars[0]["t"] if day_bars else None
    prev_all_bullish = False
    if day_start_ts is not None:
        prior = [b for b in history_bars if b["t"] < day_start_ts]
        if prior:
            prev_all_bullish = snapshot_at(states, spec, prior[-1]["t"] + base_step)["all_bullish"]
    fresh_today = False

    for b in day_bars:
        at_ts = b["t"] + base_step
        bi = base_idx_by_t.get(b["t"])
        ef = base_fast[bi] if bi is not None else None
        es = base_slow[bi] if bi is not None else None

        for tf in spec["timeframes"]:
            st = states[tf]
            if st["unavailable"]:
                continue
            tf_bars = st["bars"]
            p = ptrs[tf]
            step = st["step"]
            while p + 1 < len(tf_bars) and tf_bars[p + 1]["t"] + step <= at_ts:
                p += 1
            ptrs[tf] = p

        snap = _combine_snapshot(states, spec, ptrs, format_ts=format_ts)
        if not prev_all_bullish and snap["all_bullish"]:
            fresh_today = True
        prev_all_bullish = snap["all_bullish"]
        results[b["t"]] = {
            "ema_fast": _r2(ef),
            "ema_slow": _r2(es),
            "all_bullish": snap["all_bullish"],
            "fresh_today": fresh_today,
            "snapshot": snap,
        }
    return states, results


def format_indicator_lines(snap, currency="$", heading=None):
    """Format a multi-timeframe EMA snapshot into concise human-readable lines."""
    if not snap:
        return []
    fast, slow = snap["periods"]
    title = heading or ("Indicators (%s %d,%d)" % (snap["type"], fast, slow))
    lines = ["%s%s:" % (title, " [ALL BULLISH]" if snap.get("all_bullish") else "")]
    fk, sk = "ema%d" % fast, "ema%d" % slow
    for tf, row in snap["timeframes"].items():
        ef, es, lc = row.get(fk), row.get(sk), row.get("last_close")
        if ef is None or es is None or lc is None:
            extra = (" (%d bars)" % row["bars"]) if row.get("bars") else ""
            lines.append("  %-3s: %s%s" % (tf, row["bias"], extra))
        else:
            btime = (" @ %s" % row["bar_start"]) if row.get("bar_start") else ""
            lines.append(
                "  %-3s: %s  [close %s%.2f, EMA%d %s%.2f, EMA%d %s%.2f, %d bars%s]"
                % (tf, row["bias"], currency, lc, fast, currency, ef, slow, currency, es, row["bars"], btime)
            )
    return lines


def ema_short_summary(snap):
    """Compact per-timeframe status string for watchlist tables, e.g. '5m:bull 15m:bear'."""
    if not snap:
        return "-"
    parts = []
    for tf, row in snap["timeframes"].items():
        bias = row.get("bias") or ""
        if row.get("aligned_bullish"):
            tag = "bull"
        elif bias.startswith("Bearish ("):
            tag = "bear"
        elif bias.startswith("Bullish cross"):
            tag = "xcross+"
        elif bias.startswith("Bearish cross"):
            tag = "xcross-"
        elif bias.startswith("Insufficient") or bias.startswith("Requires"):
            tag = "n/a"
        else:
            tag = "flat"
        parts.append("%s:%s" % (tf, tag))
    return " ".join(parts) if parts else "-"
