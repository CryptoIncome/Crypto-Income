"""Market-data adapters. Demo candles are synthetic and not broker prices."""
import math, random, time

PAIRS = ["AUD/CAD OTC", "EUR/USD OTC", "GBP/JPY OTC", "USD/JPY OTC", "EUR/GBP OTC"]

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
                "high": round(max(o,c) + rng.uniform(.01,.08), 5),
                "low": round(min(o,c) - rng.uniform(.01,.08), 5),
                "close": round(c, 5)
            })
            price = c
        return rows

class LiveOTCFeed:
    def candles(self, symbol: str, limit: int = 120):
        raise RuntimeError(
            "No verified OTC feed configured. Connect a permitted source for exact OTC candles."
        )

def get_feed(demo: bool):
    return DemoFeed() if demo else LiveOTCFeed()
