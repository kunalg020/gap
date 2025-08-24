
import datetime as dt
import pytz

IST = pytz.timezone("Asia/Kolkata")

MARKET_OPEN = dt.time(9, 15)   # 09:15
MARKET_TRACK_START = dt.time(9, 20)
MARKET_CLOSE = dt.time(15, 30) # 15:30

def now_ist():
    return dt.datetime.now(IST)

def today_ist():
    n = now_ist()
    return dt.date(n.year, n.month, n.day)

def is_weekend(date_obj):
    return date_obj.weekday() >= 5  # 5,6 = Sat, Sun

def sleep_seconds_until(target_time: dt.time):
    """Return seconds to sleep until target_time (today IST). If past, return secs until tomorrow's target_time."""
    n = now_ist()
    target_dt = IST.localize(dt.datetime.combine(n.date(), target_time))
    if n >= target_dt:
        # schedule for tomorrow
        target_dt = target_dt + dt.timedelta(days=1)
    return max(1, int((target_dt - n).total_seconds()))

def is_market_session():
    n = now_ist().time()
    return (n >= MARKET_OPEN) and (n <= MARKET_CLOSE)

def within_tracking_window():
    n = now_ist().time()
    return (n >= MARKET_TRACK_START) and (n <= MARKET_CLOSE)

def ist_date_str(d: dt.date):
    return d.strftime("%Y-%m-%d")
