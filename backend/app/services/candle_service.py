import os
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

load_dotenv()

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
STOCK_CANDLES_URL = "https://finnhub.io/api/v1/stock/candle"


def fetch_stock_candles(
    ticker: str,
    resolution: str = "60",
    days_back: int = 30,
):
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days_back)

    response = requests.get(
        STOCK_CANDLES_URL,
        params={
            "symbol": ticker,
            "resolution": resolution,
            "from": int(start.timestamp()),
            "to": int(now.timestamp()),
            "token": FINNHUB_API_KEY,
        },
        timeout=15,
    )
    if not response.ok:
        raise RuntimeError(
            f"Finnhub candles request failed: {response.status_code} {response.text}"
    )
    data = response.json()

    if data.get("s") != "ok":
        return []

    candles = []
    timestamps = data.get("t", [])
    opens = data.get("o", [])
    highs = data.get("h", [])
    lows = data.get("l", [])
    closes = data.get("c", [])
    volumes = data.get("v", [])

    for i in range(len(timestamps)):
        candles.append(
            {
                "ticker": ticker.upper(),
                "timestamp": timestamps[i],
                "open": opens[i],
                "high": highs[i],
                "low": lows[i],
                "close": closes[i],
                "volume": volumes[i],
            }
        )

    return candles
