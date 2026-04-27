import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("FINNHUB_API_KEY")
BASE_URL = "https://finnhub.io/api/v1/quote"


def get_stock_price(ticker: str):
    try:
        response = requests.get(
            BASE_URL,
            params={
                "symbol": ticker,
                "token": API_KEY,
            },
            timeout=5,
        )

        data = response.json()

        return {
            "ticker": ticker,
            "price": data.get("c"),
            "prev_close": data.get("pc")
        }

    except Exception:
        return {
            "ticker": ticker,
            "price": None,
        }
