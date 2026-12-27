"""Example indicator strategy. Score is not a win probability."""
def ema(values, period):
    if len(values) < period:
        return []
    k = 2 / (period + 1)
    result = [sum(values[:period]) / period]
    for value in values[period:]:
        result.append(value * k + result[-1] * (1-k))
    return result

def rsi(values, period=14):
    if len(values) <= period:
        return None
    changes = [b-a for a,b in zip(values[:-1], values[1:])]
    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain*(period-1)+gain)/period
        avg_loss = (avg_loss*(period-1)+loss)/period
    if avg_loss == 0:
        return 100.0
    return 100 - 100/(1 + avg_gain/avg_loss)

def analyze(candles):
    closes = [float(c["close"]) for c in candles]
    if len(closes) < 40:
        return {"side":"WAIT", "score":0, "reason":"Недостаточно свечей"}
    fast, slow = ema(closes, 9), ema(closes, 21)
    strength = rsi(closes, 14)
    if strength is None:
        return {"side":"WAIT", "score":0, "reason":"Недостаточно данных"}
    up = fast[-1] > slow[-1] and closes[-1] > closes[-2] and 50 < strength < 70
    down = fast[-1] < slow[-1] and closes[-1] < closes[-2] and 30 < strength < 50
    if up:
        return {"side":"BUY", "score":70, "reason":f"EMA9 выше EMA21; RSI {strength:.1f}"}
    if down:
        return {"side":"SELL", "score":70, "reason":f"EMA9 ниже EMA21; RSI {strength:.1f}"}
    return {"side":"WAIT", "score":0, "reason":f"Условия не совпали; RSI {strength:.1f}"}
