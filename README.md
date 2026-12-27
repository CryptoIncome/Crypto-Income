# CRYPTO INCOME — OTC Signals Starter

Telegram signals bot + modern dark web dashboard.

## Initial configuration
- Brand: CRYPTO INCOME
- Market: OTC instruments
- Expiry display: 30 seconds
- Mode: signals only (no broker login and no automatic orders)
- Demo mode: ON by default

## Important OTC data limitation
The included feed is synthetic demo data for testing the software only. It is not Pocket Option pricing and must never be treated as a live trading signal. Ordinary Forex prices are not a substitute for broker-specific OTC prices.

To enable real signals, connect a permitted, reliable source that explicitly provides the exact OTC instruments and timestamps you intend to analyze. Implement it in `app/feed.py`, verify symbol mapping and candle quality, then configure `DEMO_MODE=false`.

## Run locally
Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your Telegram bot token to .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 for the dashboard.

In another terminal, run:
```bash
python -m app.telegram_bot
```

## Telegram commands
- `/start` — welcome and controls
- `/pairs` — available demo symbols
- `/signal` — request a candidate signal
- `/history` — recent in-memory signal history

## API
- `GET /api/status`
- `GET /api/pairs`
- `GET /api/signal/{symbol}`
- `GET /api/history`

## Signal interpretation
The starter strategy uses EMA(9/21), RSI(14), and recent momentum as a transparent example. The score is a heuristic alignment score, **not a probability of winning**. It is not evidence of profitability. Validate with historical data and paper trading before relying on any strategy.

## Security
Never send broker passwords, session cookies, or account tokens to this project. The bot does not connect to or place trades on Pocket Option.
