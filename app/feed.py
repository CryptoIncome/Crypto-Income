
"""Market-data adapters for CRYPTO INCOME."""
import math
import os
import random
import time
import threading

from otcharts import Client

PAIRS = [
    "AUD/CAD OTC",
    "EUR/USD OTC",
    "GBP/JPY OTC",
    "USD/JPY OTC",
    "EUR/GBP OTC",
]

_cache = {}
_symbols = None
_lock = threading.RLock()
CACHE_SECONDS = 300


class DemoFeed:
    def candles(self, symbol: str, limit: int = 120):
        seed = sum(map(ord, symbol))
        rng = random.Random(seed + int(time.time() // 60))
        price = 100 + seed % 50
        now = int(time.time())
        rows = []

        for i in range(limit):
            drift = math.sin((i + seed) / 8) * 0.08 + rng.uniform(-0.12, 0.12)
            o, c = price, max(1, price + drift)
            rows.append({
                "time": now - (limit-i)*60,
                "open": round(o, 5),
                "high": round(max(o, c) + rng.uniform(.01, .08), 5),
                "low": round(min(o, c) - rng.uniform(.01, .08), 5),
                "close": round(c, 5),
            })
            price = c

        return rows


class LiveOTCFeed:
    def __init__(self):
        if not os.getenv("OTCHARTS_API_KEY", "").strip():
            raise RuntimeError("OTCHARTS_API_KEY is missing in Render")

        self.client = Client()

    def get_symbols(self):
        global _symbols

        with _lock:
            if _symbols is None:
                _symbols = self.client.symbols("otc")
            return _symbols

    @staticmethod
    def normalize(value):
        return "".join(
            char for char in str(value).upper()
            if char.isalnum()
        ).removesuffix("OTC")

    def resolve_symbol(self, display_name):
        wanted = self.normalize(display_name)

        for item in self.get_symbols():
            if self.normalize(item.name) == wanted:
                return item

        raise RuntimeError(
            f"{display_name} is not available in your OTCharts plan"
        )

    def candles(self, symbol: str, limit: int = 120):
        key = self.normalize(symbol)
        now = time.time()

        with _lock:
            cached = _cache.get(key)
            if cached and now - cached["time"] < CACHE_SECONDS:
                return cached["candles"]

            instrument = self.resolve_symbol(symbol)

            if instrument.open is False:
                raise RuntimeError(f"{symbol} is closed at the broker")

            # 60-second candles; this is separate from signal expiry.
            bars = self.client.candles(
                "otc",
                instrument.symbol,
                tf=60,
                limit=min(max(limit, 40), 300),
            )

            if not bars or len(bars) < 40:
                raise RuntimeError("OTCharts returned fewer than 40 candles")

            result = []
            for bar in bars:
                result.append({
                    "time": bar.time,
                    "open": float(bar.open),
                    "high": float(bar.high),
                    "low": float(bar.low),
                    "close": float(bar.close),
                })

            _cache[key] = {
                "time": now,
                "candles": result,
            }

            return result


def get_feed(demo: bool):
    return DemoFeed() if demo else LiveOTCFeed()

