import os, time
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv
from app.feed import PAIRS, get_feed
from app.strategy import analyze

load_dotenv()
DEMO = os.getenv("DEMO_MODE", "true").lower() == "true"
feed = get_feed(DEMO)
history = []
app = FastAPI(title="CRYPTO INCOME Signals")

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")

@app.get("/api/status")
def status():
    return {"brand":"CRYPTO INCOME", "market":"OTC", "expiry_seconds":30,
            "mode":"DEMO" if DEMO else "LIVE_FEED", "live_feed_configured":not DEMO}

@app.get("/api/pairs")
def pairs():
    return {"pairs":PAIRS}

@app.get("/api/signal/{symbol:path}")
def signal(symbol: str):
    if symbol not in PAIRS:
        raise HTTPException(404, "Unknown instrument")
    try:
        result = analyze(feed.candles(symbol))
    except Exception as exc:
        raise HTTPException(503, str(exc))
    item = {"id":int(time.time()), "symbol":symbol, **result,
            "expiry_seconds":30, "created_at":time.strftime("%H:%M:%S"),
            "data_mode":"DEMO" if DEMO else "LIVE_FEED"}
    if result["side"] != "WAIT":
        history.insert(0, item)
        del history[50:]
    return item

@app.get("/api/history")
def get_history():
    return {"items":history}
