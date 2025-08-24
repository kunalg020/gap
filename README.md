
# Gap Scanner (Render-ready)

A cloud worker that:
- At **9:15 AM IST**: scans Nifty/F&O symbols for **+/- 1.5% to 2.0%** gap vs previous close.
- From **9:20 AM to 3:30 PM IST**: tracks only those gap candidates and pushes **Telegram alerts** (break of day high/low, VWAP cross, >2% move from open).

Designed for **Render** (Background Worker). Works with **Dhan** chart endpoints.

---

## 1) Quick Start on Render

1. **Fork/Upload this repo to GitHub**.
2. On Render, create a **Background Worker** → Connect to this repo.
3. **Start command:**

```
python main.py
```

4. Set **Environment Variables** in Render → *Settings → Environment*:

- `DHAN_AUTH_TOKEN` → your Dhan API token
- `TELEGRAM_BOT_TOKEN` → your Telegram bot token
- `TELEGRAM_CHAT_ID` → your Telegram chat ID
- `SYMBOLS` *(optional)* → comma-separated list of symbols (e.g., `RELIANCE,TCS,INFY,HDFCBANK`)
- `INTERVAL_SECONDS` *(optional)* → tracking interval in seconds (default `300`)
- `MARKET` *(optional)* → exchange, default `NSE`

> Tip: Keep the worker always-on. It sleeps outside market hours and wakes up automatically.

---

## 2) What it does

- **Gap Scan (9:15 IST):**
  - Fetch previous day **close** (1D candles).
  - Fetch today's **open** (first intraday candle for today at 09:15).
  - Compute **Gap % = (Open - PrevClose) / PrevClose * 100**.
  - Shortlist stocks with **1.5% ≤ |Gap %| ≤ 2.0%**.
  - Post the shortlist to Telegram.

- **Intraday Tracking (till 15:30 IST):**
  - Pull 1m/5m intraday candles.
  - Track day **high/low**, **VWAP**, and **% from open**.
  - **Alert** on:
    - Break of **day high/low**
    - **VWAP** cross (from below or above)
    - Move **beyond ±2.0%** from open
  - Posts concise updates to Telegram and avoids duplicate spam using state flags.

> NSE holidays/weekends: if no fresh candles, the scanner simply skips and sleeps to the next session.

---

## 3) Local Run (optional)

Create a virtualenv and run locally:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export DHAN_AUTH_TOKEN="..."
export TELEGRAM_BOT_TOKEN="..."
export TELEGRAM_CHAT_ID="..."
python main.py
```

---

## 4) Symbols

- By default we include a compact **F&O/NIFTY** starter list in `symbols.txt`.
- You can override by setting the **SYMBOLS** env var (comma separated) or by editing `symbols.txt`.

---

## 5) Notes on Dhan Endpoints

The code uses the same path style you've used earlier:

```
/chart/historical/{symbol}/NSE/1d
/chart/intraday/{symbol}/NSE/1m
/chart/intraday/{symbol}/NSE/5m
```

If Dhan modifies these endpoints or requires additional query params, adjust in `dhan.py`.

---

## 6) File Structure

```
.
├── main.py              # Orchestrator: schedule, gap scan, tracking loop
├── dhan.py              # Thin client for Dhan chart APIs
├── telegram_bot.py      # Telegram helpers
├── utils.py             # Timezone helpers, VWAP, etc.
├── requirements.txt
├── render.yaml          # Render background worker config
├── symbols.txt          # Default symbols list (editable)
└── README.md
```

---

## 7) Render Config

You can either set the worker via dashboard or keep `render.yaml` in the repo.

```yaml
services:
  - type: worker
    name: gap-scanner-worker
    env: python
    plan: starter
    buildCommand: "pip install -r requirements.txt"
    startCommand: "python main.py"
    envVars:
      - key: DHAN_AUTH_TOKEN
        sync: false
      - key: TELEGRAM_BOT_TOKEN
        sync: false
      - key: TELEGRAM_CHAT_ID
        sync: false
      - key: SYMBOLS
        sync: false
      - key: INTERVAL_SECONDS
        value: "300"
      - key: MARKET
        value: "NSE"
```

---

## 8) Alerts Examples

- `RELIANCE ▲ New Day High 2921.5 (from open +1.84%)`
- `INFY ▼ VWAP cross down @ 1612.4`
- `HDFCBANK ▶ +2.05% from open`

---

## 9) Disclaimer

This is provided for educational purposes. Market data/APIs may change. Always validate signals before trading.
