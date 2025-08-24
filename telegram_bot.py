
import os
import requests

BOT = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

def send(text: str):
    if not BOT or not CHAT_ID:
        return
    try:
        url = f"https://api.telegram.org/bot{BOT}/sendMessage"
        data = {"chat_id": CHAT_ID, "text": text}
        requests.post(url, data=data, timeout=10)
    except Exception as e:
        # best-effort
        pass
