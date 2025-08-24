
import os
import time
from math import fabs

from utils import (
    now_ist, today_ist, is_weekend, sleep_seconds_until,
    MARKET_OPEN, MARKET_TRACK_START, MARKET_CLOSE, within_tracking_window
)
from dhan import get_prev_close, get_intraday, extract_today_open_from_intraday
from telegram_bot import send as tg

INTERVAL_SECONDS = int(os.getenv("INTERVAL_SECONDS", "300"))
SYMBOLS_ENV = os.getenv("SYMBOLS", "").strip()
SYMBOLS = []

def load_symbols():
    global SYMBOLS
    if SYMBOLS_ENV:
        SYMBOLS = [s.strip().upper() for s in SYMBOLS_ENV.split(",") if s.strip()]
    elif os.path.exists("symbols.txt"):
        with open("symbols.txt") as f:
            SYMBOLS[:] = [line.strip().upper() for line in f if line.strip() and not line.startswith("#")]
    else:
        SYMBOLS[:] = ["RELIANCE","TCS","HDFCBANK","INFY","ICICIBANK","LT","SBIN","BAJFINANCE","ITC"]

def gap_scan():
    candidates = {}
    for sym in SYMBOLS:
        prev_close = get_prev_close(sym)
        intraday = get_intraday(sym, "1m")
        today_open = extract_today_open_from_intraday(intraday)
        if prev_close is None or today_open is None:
            continue
        gap_pct = ((today_open - prev_close) / prev_close) * 100.0
        if 1.5 <= fabs(gap_pct) <= 2.0:
            candidates[sym] = {
                "prev_close": prev_close,
                "open": today_open,
                "gap_pct": gap_pct
            }
    return candidates

def summarize_candidates(cands: dict):
    if not cands:
        return "No stocks opened between ±1.5% and ±2.0% today."
    lines = ["Gap candidates (±1.5% to ±2.0%):"]
    for s, d in sorted(cands.items()):
        direction = "up" if d["gap_pct"] > 0 else "down"
        lines.append(f"- {s}: {d['gap_pct']:.2f}% {direction} | open {d['open']:.2f} vs prev {d['prev_close']:.2f}")
    return "\n".join(lines)

def compute_day_stats(intraday):
    """Return last price, day high, day low, cumulative vwap if possible."""
    if not intraday:
        return None
    # Filter only today's candles
    from dateutil import parser
    from utils import IST, today_ist
    today = today_ist()
    todays = []
    for c in intraday:
        ts = c.get("startTime") or c.get("time")
        if not ts:
            continue
        try:
            d = parser.parse(str(ts)).astimezone(IST).date()
        except:
            continue
        if d == today:
            todays.append(c)
    if not todays:
        return None
    highs = []
    lows  = []
    v_sum = 0.0
    pv_sum = 0.0
    last_close = None
    for c in todays:
        try:
            h = float(c.get("high"))
            l = float(c.get("low"))
            o = float(c.get("open"))
            cl = float(c.get("close"))
            v = float(c.get("volume", 0) or 0)
        except Exception:
            continue
        highs.append(h)
        lows.append(l)
        last_close = cl
        # VWAP using typical price
        tp = (h + l + cl) / 3.0
        pv_sum += tp * v
        v_sum += v
    day_high = max(highs) if highs else None
    day_low  = min(lows) if lows else None
    vwap = (pv_sum / v_sum) if v_sum > 0 else None
    return {
        "last": last_close,
        "high": day_high,
        "low": day_low,
        "vwap": vwap,
    }

def track_loop(candidates):
    # Alert state: to reduce spam
    state = {sym: {"hi": False, "lo": False, "vwap_up": None, "moved_2p": False} for sym in candidates}

    while within_tracking_window():
        for sym, base in list(candidates.items()):
            data5 = get_intraday(sym, "5m")
            stats = compute_day_stats(data5)
            if not stats:
                continue
            last = stats["last"]
            high = stats["high"]
            low  = stats["low"]
            vwap = stats["vwap"]
            o = base["open"]
            if last is None or o is None:
                continue

            # Triggers
            # 1) New Day High
            if high and last >= high and not state[sym]["hi"]:
                pct = ((last - o)/o)*100.0
                tg(f"{sym} ▲ New Day High {last:.2f} (from open {pct:.2f}%)")
                state[sym]["hi"] = True

            # 2) New Day Low
            if low and last <= low and not state[sym]["lo"]:
                pct = ((last - o)/o)*100.0
                tg(f"{sym} ▼ New Day Low {last:.2f} (from open {pct:.2f}%)")
                state[sym]["lo"] = True

            # 3) VWAP cross
            if vwap:
                was = state[sym]["vwap_up"]
                now = last >= vwap
                if was is None:
                    state[sym]["vwap_up"] = now
                elif was != now:
                    direction = "up" if now else "down"
                    tg(f"{sym} ▶ VWAP cross {direction} @ {last:.2f}")
                    state[sym]["vwap_up"] = now

            # 4) Beyond ±2.0% from open
            move_pct = ((last - o)/o)*100.0
            if abs(move_pct) >= 2.0 and not state[sym]["moved_2p"]:
                arrow = "▶"
                tg(f"{sym} {arrow} {move_pct:.2f}% from open ({o:.2f}→{last:.2f})")
                state[sym]["moved_2p"] = True

        time.sleep(INTERVAL_SECONDS)

def run_once_for_day():
    # Skip weekends
    if is_weekend(today_ist()):
        # Sleep until next 09:15
        secs = sleep_seconds_until(MARKET_OPEN)
        time.sleep(secs)
        return

    # Wait until 09:15 if started earlier
    now = now_ist().time()
    if now < MARKET_OPEN:
        time.sleep(sleep_seconds_until(MARKET_OPEN))

    # GAP SCAN (09:15)
    tg("⏰ Running gap scan (±1.5% to ±2.0%)...")
    cands = gap_scan()
    tg(summarize_candidates(cands))

    # TRACK (09:20 → 15:30)
    while now_ist().time() < MARKET_TRACK_START:
        time.sleep(1)
    if cands:
        tg("📊 Tracking gap candidates until 15:30 IST...")
        track_loop(cands)
    tg("✅ Tracking window closed.")

    # Sleep to next day 09:15
    time.sleep(sleep_seconds_until(MARKET_OPEN))

def main():
    load_symbols()
    tg("🚀 Gap Scanner worker started.")
    while True:
        run_once_for_day()

if __name__ == "__main__":
    main()
