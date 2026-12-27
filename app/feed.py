
"""Market-data adapters for CRYPTO INCOME."""
import math
import random
import time
from datetime import datetime, timezone

import httpx

PAIRS = [
    "AUD/CAD",
    "EUR/USD",
    "GBP/JPY",
    "USD/JPY",
    "EUR/GBP",
]

SYMBOLS = {
    "AUD/CAD": "AUDCAD",
    "EUR/USD": "EURUSD",
    "GBP/JPY": "GBPJPY",
    "USD/JPY": "USDJPY",
    "EUR/GBP": "EURGBP",
}

_cache = {}
CACHE_SECONDS = 30


class DemoFeed:
    def candles(self, symbol: str, limit: int = 120):
        seed = sum(map(ord, symbol))
        rng = random.Random(seed + int(time.time() // 60))
        price = 100 + seed % 50
        now = int(time.time())
        rows = []

        for i in range(limit):
            drift = math.sin((i + seed) / 8) * 0.08
            drift += rng.uniform(-0.12, 0.12)
            o, c = price, max(1, price + drift)
            rows.append({
                "time": now - (limit-i)*60,
                "open": round(o, 5),
                "high": round(max(o, c) + 0.05, 5),
                "low": round(min(o, c) - 0.05, 5),
                "close": round(c, 5),
            })
            price = c

        return rows


class BiquoteFeed:
    def candles(self, symbol: str, limit: int = 120):
        symbol = symbol.replace(" OTC", "").strip()
        api_symbol = SYMBOLS.get(symbol)

        if not api_symbol:
            raise RuntimeError(f"Unknown instrument: {symbol}")

        now = time.time()
        cached = _cache.get(api_symbol)

        if cached and now - cached["time"] < CACHE_SECONDS:
            return cached["candles"]

        url = f"https://biquote.io/api/{api_symbol}/ohlc"

        response = httpx.get(
            url,
            params={"interval": "1m", "limit": limit},
            timeout=15,
        )
        response.raise_for_status()

        data = response.json()
        bars = data.get("bars", [])

        # Use only completed candles.
        closed = [bar for bar in bars if not bar.get("isOpen", False)]

        if len(closed) < 40:
            raise RuntimeError("Not enough completed Forex candles")

        result = []

        for bar in closed:
            timestamp = datetime.fromisoformat(
                bar["openTime"].replace("Z", "+00:00")
            ).timestamp()

            result.append({
                "time": int(timestamp),
                "open": float(bar["open"]),
                "high": float(bar["high"]),
                "low": float(bar["low"]),
                "close": float(bar["close"]),
            })

        result.sort(key=lambda candle: candle["time"])

        # Do not generate signals from stale market data.
        last_candle_time = result[-1]["time"]

        if time.time() - (last_candle_time + 60) > 600:
            raise RuntimeError(
                "Forex market is closed or quotes are outdated"
            )

        _cache[api_symbol] = {
            "time": now,
            "candles": result,
        }

        return result


def get_feed(demo: bool):
    return DemoFeed() if demo else BiquoteFeed() 
    # Temporary compatibility for the old diagnostic endpoint.
class LiveOTCFeed:
    def __init__(self):
        raise RuntimeError("OTCharts is no longer used. Use Biquote Forex feed.")
