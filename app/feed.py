
"""Market-data adapters for CRYPTO INCOME.
Demo candles are synthetic. Live candles are fetched from OTCharts.
"""
import math
import os
import random
import re
import threading
import time

import httpx

PAIRS = [
    "AUD/CAD OTC",
    "EUR/USD OTC",
    "GBP/JPY OTC",
    "USD/JPY OTC",
    "EUR/GBP OTC",
]

BASE_URL = "https://otcharts.com"
VENUE = "otc"
TIMEFRAME = 30

# Shared cache: website and Telegram use the same Python process.
_cache = {}
_symbols_cache = None
_cache_lock = threading.RLock()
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
        self.api_key = os.getenv("OTCHARTS_API_KEY", "").strip()
        if not self.api_key:
            raise RuntimeError("OTCHARTS_API_KEY is missing in Render")

        self.client = httpx.Client(
            base_url=BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "CryptoIncome/1.0",
            },
            timeout=15.0,
        )

    @staticmethod
    def normalize(value):
        value = re.sub(r"[^A-Z0-9]", "", str(value).upper())
        return value.removesuffix("OTC")

    def get_symbols(self):
        global _symbols_cache

        with _cache_lock:
            if _symbols_cache is not None:
                return _symbols_cache

            response = self.client.get(
                "/v1/symbols",
                params={"venue": VENUE},
            )
            self.check_response(response, "symbols")

            data = response.json()
            symbols = data.get("symbols", [])

            if not symbols:
                raise RuntimeError("OTCharts returned an empty symbol list")

            _symbols_cache = symbols
            return symbols

    def resolve_symbol(self, display_name):
        wanted = self.normalize(display_name)

        for item in self.get_symbols():
            name = self.normalize(item.get("name", ""))
            symbol = self.normalize(item.get("symbol", ""))

            if wanted == name or wanted == symbol:
                return item

        raise RuntimeError(
            f"{display_name} was not found in the OTCharts OTC catalogue"
        )

    @staticmethod
    def check_response(response, endpoint):
        if response.status_code >= 400:
            try:
                detail = response.json().get("error", response.text)
            except Exception:
                detail = response.text

            raise RuntimeError(
                f"OTCharts {endpoint}: HTTP {response.status_code}: {detail}"
            )

    def candles(self, symbol: str, limit: int = 120):
        cache_key = self.normalize(symbol)
        now = time.time()

        with _cache_lock:
            cached = _cache.get(cache_key)
            if cached and now - cached["time"] < CACHE_SECONDS:
                return cached["candles"]

            instrument = self.resolve_symbol(symbol)
            api_symbol = instrument["symbol"]

            if instrument.get("open") is False:
                raise RuntimeError(f"{symbol} is currently closed at the broker")

            response = self.client.get(
                "/v1/candles",
                params={
                    "venue": VENUE,
                    "symbol": api_symbol,
                    "tf": TIMEFRAME,
                    "limit": min(max(int(limit), 40), 500),
                },
            )
            self.check_response(response, "candles")

            data = response.json()
            rows = data.get("candles", [])

            if not rows:
                raise RuntimeError("OTCharts returned no candles")

            gaps = data.get("gaps", {})
            if gaps.get("runs", 0) > 0:
                raise RuntimeError(
                    "OTCharts candle history contains gaps; signal withheld"
                )

            result = []
            for candle in rows:
                required = ("time", "open", "high", "low", "close")
                if not all(key in candle for key in required):
                    raise RuntimeError("OTCharts returned an incomplete candle")

                result.append({
                    "time": candle["time"],
                    "open": float(candle["open"]),
                    "high": float(candle["high"]),
                    "low": float(candle["low"]),
                    "close": float(candle["close"]),
                })

            _cache[cache_key] = {
                "time": now,
                "candles": result,
            }
            return result


def get_feed(demo: bool):
    return DemoFeed() if demo else LiveOTCFeed()

