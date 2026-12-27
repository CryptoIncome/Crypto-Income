
import os
import time
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv

from app.feed import PAIRS, get_feed, LiveOTCFeed
from app.strategy import analyze
from app.telegram_bot import dp, TOKEN, bot

load_dotenv()

DEMO = os.getenv("DEMO_MODE", "true").lower() == "true"
feed = get_feed(DEMO)
history = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    polling_task = None

    if TOKEN and bot:
        polling_task = asyncio.create_task(dp.start_polling(bot))

    yield

    if polling_task:
        await dp.stop_polling()
        await polling_task
        await bot.session.close()


app = FastAPI(title="CRYPTO INCOME Signals", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return Path(__file__).with_name("dashboard.html").read_text(
        encoding="utf-8"
    )


@app.get("/api/status")
def status():
    return {
        "brand": "CRYPTO INCOME",
        "market": "OTC",
        "expiry_seconds": 30,
        "mode": "DEMO" if DEMO else "LIVE_FEED",
        "live_feed_configured": not DEMO
    }

@app.get("/api/otc-check")
def otc_check():
    try:
        client = LiveOTCFeed()
        symbols = client.get_symbols()

        return {
            "status": "OK",
            "count": len(symbols),
            "instruments": [
                {
                    "name": item.name,
                    "symbol": item.symbol,
                    "open": item.open
                }
                for item in symbols
            ]
        }
    except Exception as exc:
        raise HTTPException(503, str(exc))
@app.get("/api/pairs")
def pairs():
    return {"pairs": PAIRS}


@app.get("/api/signal/{symbol:path}")
def signal(symbol: str):
    if symbol not in PAIRS:
        raise HTTPException(404, "Unknown instrument")

    try:
        result = analyze(feed.candles(symbol))
    except Exception as exc:
        raise HTTPException(503, str(exc))

    item = {
        "id": int(time.time()),
        "symbol": symbol,
        **result,
        "expiry_seconds": 30,
        "created_at": time.strftime("%H:%M:%S"),
        "data_mode": "DEMO" if DEMO else "LIVE_FEED"
    }

    if result["side"] != "WAIT":
        history.insert(0, item)
        del history[50:]

    return item


@app.get("/api/history")
def get_history():
    return {"items": history}
