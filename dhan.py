
import os
import requests
from dateutil import parser
from utils import today_ist, IST, ist_date_str

AUTH = os.getenv("DHAN_AUTH_TOKEN", "").strip()
MARKET = os.getenv("MARKET", "NSE").strip() or "NSE"

HEADERS = {"Authorization": f"Bearer {AUTH}"} if AUTH else {}

BASE = "https://api.dhan.co"

def _get_json(path):
    url = f"{BASE}{path}"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()

def get_prev_close(symbol: str) -> float | None:
    """Return the previous trading day's close from /chart/historical/{symbol}/NSE/1d"""
    try:
        data = _get_json(f"/chart/historical/{symbol}/{MARKET}/1d")
        if not data:
            return None
        # Expect list of candles [{open, high, low, close, startTime, endTime, volume, ...}]
        # Take the last item that is strictly before today (IST).
        today = ist_date_str(today_ist())
        prev = None
        for c in data[::-1]:
            # some APIs return ISO timestamps; tolerate both date-only and ISO.
            ts = c.get("startTime") or c.get("time") or c.get("date")
            if not ts:
                continue
            try:
                d = parser.parse(str(ts)).astimezone(IST).date()
            except:
                # try raw date fallback
                d = parser.parse(str(ts) + "T00:00:00").astimezone(IST).date()
            if str(d) < today:
                prev = c
                break
        return float(prev.get("close")) if prev else None
    except Exception:
        return None

def get_intraday(symbol: str, interval: str = "1m"):
    """Return intraday candles list for today and (maybe) prior. We'll filter by today's date in caller."""
    try:
        return _get_json(f"/chart/intraday/{symbol}/{MARKET}/{interval}")
    except Exception:
        return []

def extract_today_open_from_intraday(candles: list) -> float | None:
    """Find first candle that belongs to today's date (IST)."""
    if not candles:
        return None
    today = today_ist()
    first = None
    for c in candles:
        ts = c.get("startTime") or c.get("time")
        if not ts:
            continue
        try:
            d = parser.parse(str(ts)).astimezone(IST).date()
        except:
            continue
        if d == today:
            first = c
            break
    if not first:
        return None
    try:
        return float(first.get("open"))
    except Exception:
        return None
