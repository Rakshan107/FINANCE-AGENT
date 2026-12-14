"""Classic chart pattern detectors for daily closes and OHLC bar series.

Standard library only. All detectors return pattern keys from CHART_PATTERNS
and work on both close-only series (highs=lows=closes) and full OHLC bars.
"""

CHART_PATTERNS = [
    ("bear_flag", "bear flag"),
    ("double_bottom", "double bottom"),
    ("double_top", "double top"),
    ("triple_bottom", "triple bottom"),
    ("triple_top", "triple top"),
    ("inv_head_shoulders", "inverse head and shoulders"),
    ("head_shoulders", "head and shoulders"),
    ("ascending_triangle", "ascending triangle"),
    ("descending_triangle", "descending triangle"),
    ("sym_triangle", "symmetrical triangle"),
    ("rising_wedge", "rising wedge"),
    ("falling_wedge", "falling wedge"),
    ("cup_handle", "cup and handle"),
    ("rectangle", "rectangle / horizontal range"),
]
CHART_PATTERN_LABELS = dict(CHART_PATTERNS)


def _find_pivots(highs, lows, wing=2):
    """Return (swing_highs, swing_lows) as [(index, price), ...]."""
    n = len(highs)
    if n < 2 * wing + 1:
        return [], []
    sh, sl = [], []
    for i in range(wing, n - wing):
        hi = highs[i]
        lo = lows[i]
        w_hi = highs[i - wing:i + wing + 1]
        w_lo = lows[i - wing:i + wing + 1]
        if hi == max(w_hi) and any(x < hi for x in w_hi):
            if not sh or i - sh[-1][0] > wing:
                sh.append((i, hi))
            elif hi > sh[-1][1]:
                sh[-1] = (i, hi)
        if lo == min(w_lo) and any(x > lo for x in w_lo):
            if not sl or i - sl[-1][0] > wing:
                sl.append((i, lo))
            elif lo < sl[-1][1]:
                sl[-1] = (i, lo)
    return sh, sl


def _invert(closes, highs, lows):
    """Negate prices while preserving high/low ordering so bullish detectors match bearish mirrors."""
    return [-x for x in closes], [-x for x in lows], [-x for x in highs]


def _within(a, b, tol):
    """True when a and b differ by at most `tol` relative to max(|a|, |b|)."""
    denom = max(abs(a), abs(b), 1e-9)
    return abs(a - b) / denom <= tol


def detect_flag(closes):
    """True on a sharp >10% 10-bar advance followed by a <5% 5-bar consolidation."""
    if len(closes) < 16 or closes[-16] == 0 or closes[-1] == 0:
        return False
    run = (closes[-6] - closes[-16]) / abs(closes[-16])
    rng5 = (max(closes[-5:]) - min(closes[-5:])) / abs(closes[-1])
    return run > 0.10 and rng5 < 0.05


def _has_double_bottom(closes, highs, sl):
    """Detect W-shaped double bottom near or breaking above its neckline."""
    if len(sl) < 2:
        return False
    n = len(closes)
    last = closes[-1]
    recent = sl[-4:]
    for idx in range(len(recent) - 1, 0, -1):
        i2, l2 = recent[idx]
        if n - 1 - i2 > 20:
            continue
        for j in range(idx - 1, -1, -1):
            i1, l1 = recent[j]
            if i2 - i1 < 5:
                continue
            low_ref = min(l1, l2)
            if not _within(l1, l2, 0.025):
                continue
            if min(closes[i1:i2 + 1]) < low_ref - 0.01 * abs(low_ref):
                continue  # A deeper trough between L1 and L2 is a head, not a double bottom.
            peak = max(highs[i1:i2 + 1])
            if (peak - low_ref) / max(abs(peak), 1e-9) < 0.05:
                continue
            if min(closes[i2:]) >= peak - 0.01 * abs(peak):
                continue
            if peak - 0.015 * abs(peak) <= last <= peak + 0.04 * abs(peak) and last > l2 + 0.03 * abs(l2):
                return True
    return False


def _has_triple_bottom(closes, highs, sl):
    """Detect three roughly equal troughs breaking or testing the intervening neckline."""
    if len(sl) < 3:
        return False
    n = len(closes)
    last = closes[-1]
    recent = sl[-5:]
    for k in range(len(recent) - 1, 1, -1):
        i3, l3 = recent[k]
        if n - 1 - i3 > 20:
            continue
        i2, l2 = recent[k - 1]
        i1, l1 = recent[k - 2]
        if i2 - i1 < 4 or i3 - i2 < 4:
            continue
        lo_min, lo_max = min(l1, l2, l3), max(l1, l2, l3)
        if not _within(lo_min, lo_max, 0.025):
            continue
        p1 = max(highs[i1:i2 + 1])
        p2 = max(highs[i2:i3 + 1])
        neck = max(p1, p2)
        if (min(p1, p2) - lo_min) / max(abs(neck), 1e-9) < 0.04:
            continue
        if min(closes[i3:]) >= neck - 0.01 * abs(neck):
            continue
        if neck - 0.015 * abs(neck) <= last <= neck + 0.04 * abs(neck) and last > l3 + 0.025 * abs(l3):
            return True
    return False


def _has_inv_head_shoulders(closes, highs, sl):
    """Detect inverse head-and-shoulders (head deeper than balanced shoulders) near neckline breakout."""
    if len(sl) < 3:
        return False
    n = len(closes)
    last = closes[-1]
    recent = sl[-5:]
    for k in range(len(recent) - 1, 1, -1):
        i3, rs = recent[k]
        if n - 1 - i3 > 20:
            continue
        i2, head = recent[k - 1]
        i1, ls = recent[k - 2]
        if i2 - i1 < 4 or i3 - i2 < 4:
            continue
        if head >= ls - 0.02 * abs(ls) or head >= rs - 0.02 * abs(rs):
            continue
        if not _within(ls, rs, 0.04):
            continue
        p1 = max(highs[i1:i2 + 1])
        p2 = max(highs[i2:i3 + 1])
        if not _within(p1, p2, 0.05):
            continue
        neck = (p1 + p2) / 2.0
        if (min(p1, p2) - head) / max(abs(neck), 1e-9) < 0.05:
            continue
        if min(closes[i3:]) >= neck:
            continue
        if neck - 0.015 * abs(neck) <= last <= neck + 0.05 * abs(neck) and last > rs + 0.01 * abs(rs):
            return True
    return False


def _has_cup_handle(closes, highs, lows):
    """Detect U-shaped cup recovery back near prior high followed by a shallow handle."""
    if len(closes) < 35:
        return False
    wc = closes[-65:]
    wh = highs[-65:]
    wl = lows[-65:]
    n = len(wc)
    split = n - 14
    if split < 12:
        return False
    r1_i = max(range(split), key=lambda i: wh[i])
    r1 = wh[r1_i]
    r2_start = max(r1_i + 8, n - 14)
    r2_end = n - 3
    if r2_start > r2_end:
        return False
    r2_i = max(range(r2_start, r2_end + 1), key=lambda i: wh[i])
    r2 = wh[r2_i]
    if r2_i - r1_i < 8:
        return False
    b_i = min(range(r1_i + 1, r2_i), key=lambda i: wl[i])
    bottom = wl[b_i]
    if b_i - r1_i < 2 or r2_i - b_i < 2:
        return False
    depth = (r1 - bottom) / max(abs(r1), 1e-9)
    if not (0.08 <= depth <= 0.45):
        return False
    if not _within(r1, r2, 0.04):
        return False
    handle_low = min(wl[r2_i + 1:])
    handle_drop = (r2 - handle_low) / max(abs(r2), 1e-9)
    if not (0.01 <= handle_drop <= 0.08):
        return False
    if handle_low < bottom + 0.60 * (r2 - bottom):
        return False
    last = closes[-1]
    return r2 - 0.05 * abs(r2) <= last <= r2 + 0.05 * abs(r2)


def _detect_trendline_patterns(closes, sh, sl):
    """Detect the active triangle, wedge, or rectangle from the latest two swing highs and lows."""
    if len(sh) < 2 or len(sl) < 2:
        return []
    n = len(closes)
    last = closes[-1]
    scale = max(abs(last), 1e-9)
    (h1_i, h1), (h2_i, h2) = sh[-2], sh[-1]
    (l1_i, l1), (l2_i, l2) = sl[-2], sl[-1]
    if h2_i - h1_i < 4 or l2_i - l1_i < 4:
        return []
    if max(h1_i, l1_i) >= min(h2_i, l2_i):
        return []  # Require overlapping segments so both lines belong to one current formation.
    start, end = min(h1_i, l1_i), max(h2_i, l2_i)
    if n - 1 - end > 12 or not (8 <= end - start <= 55):
        return []
    height = max(h1, h2) - min(l1, l2)
    if height / scale < 0.04:
        return []

    dh = (h2 - h1) / max(abs(h1), 1e-9)
    dl = (l2 - l1) / max(abs(l1), 1e-9)
    sh_rate = dh / (h2_i - h1_i)
    sl_rate = dl / (l2_i - l1_i)
    converging = h2 > l2 and (h2 - l2) < (h1 - l1) * 0.85

    if abs(dh) <= 0.015 and dl >= 0.02:
        if l2 - 0.01 * abs(l2) <= last <= max(h1, h2) + 0.04 * abs(h2):
            return ["ascending_triangle"]
    elif abs(dl) <= 0.015 and dh <= -0.02:
        if min(l1, l2) - 0.04 * abs(l2) <= last <= h2 + 0.01 * abs(h2):
            return ["descending_triangle"]
    elif abs(dh) <= 0.015 and abs(dl) <= 0.015 and height / scale <= 0.12:
        if min(l1, l2) - 0.03 * scale <= last <= max(h1, h2) + 0.03 * scale:
            return ["rectangle"]
    elif dh <= -0.02 and dl >= 0.02 and h2 > l2 and (h2 - l2) < (h1 - l1) * 0.78:
        if l2 - 0.03 * abs(l2) <= last <= h2 + 0.03 * abs(h2):
            return ["sym_triangle"]
    elif dh >= 0.015 and dl >= 0.025 and converging and sl_rate > sh_rate * 1.25:
        if l2 - 0.03 * abs(l2) <= last <= h2 + 0.02 * abs(h2):
            return ["rising_wedge"]
    elif dh <= -0.025 and dl <= -0.015 and converging and abs(sh_rate) > abs(sl_rate) * 1.25:
        if l2 - 0.02 * abs(l2) <= last <= h2 + 0.03 * abs(h2):
            return ["falling_wedge"]
    return []


def detect_chart_patterns(closes, highs=None, lows=None, wing=2, include_bull_flag=False):
    """Detect classic bullish, bearish, and neutral chart patterns.

    Set `include_bull_flag=True` when calling outside `scan.py` (which evaluates `bull_flag` directly).
    """
    if not closes or len(closes) < 20 or any(c is None or c <= 0 for c in closes):
        return []
    hi = list(closes) if highs is None else list(highs)
    lo = list(closes) if lows is None else list(lows)
    if len(hi) != len(closes) or len(lo) != len(closes):
        return []
    if any(x is None or x <= 0 for x in hi) or any(x is None or x <= 0 for x in lo):
        return []

    # Work over the most recent ~65 bars so daily spark windows and longer 4H/1H windows behave consistently.
    c_win, h_win, l_win = list(closes[-65:]), hi[-65:], lo[-65:]
    sh, sl = _find_pivots(h_win, l_win, wing=wing)

    ic_win, ih_win, il_win = _invert(c_win, h_win, l_win)
    ish, isl = _find_pivots(ih_win, il_win, wing=wing)

    found = set()
    if include_bull_flag and detect_flag(c_win):
        found.add("bull_flag")
    if detect_flag(ic_win):
        found.add("bear_flag")
    if _has_double_bottom(c_win, h_win, sl):
        found.add("double_bottom")
    if _has_double_bottom(ic_win, ih_win, isl):
        found.add("double_top")
    if _has_triple_bottom(c_win, h_win, sl):
        found.add("triple_bottom")
    if _has_triple_bottom(ic_win, ih_win, isl):
        found.add("triple_top")
    if _has_inv_head_shoulders(c_win, h_win, sl):
        found.add("inv_head_shoulders")
    if _has_inv_head_shoulders(ic_win, ih_win, isl):
        found.add("head_shoulders")
    if _has_cup_handle(c_win, h_win, l_win):
        found.add("cup_handle")
    found.update(_detect_trendline_patterns(c_win, sh, sl))

    order = (["bull_flag"] if include_bull_flag else []) + [k for k, _ in CHART_PATTERNS]
    return [k for k in order if k in found]
