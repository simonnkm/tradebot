import os
from datetime import date, timedelta
from functools import lru_cache

import requests
from dotenv import load_dotenv
from transformers import pipeline

load_dotenv()

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
COMPANY_NEWS_URL = "https://finnhub.io/api/v1/company-news"

@lru_cache(maxsize=1)
def get_sentiment_pipeline():
    return pipeline(
        "text-classification",
        model="distilbert/distilbert-base-uncased-finetuned-sst-2-english",
        device=-1,
    )


def fetch_company_news(ticker: str, days_back: int = 7, limit: int = 8):
    today = date.today()
    start = today - timedelta(days=days_back)

    response = requests.get(
        COMPANY_NEWS_URL,
        params={
            "symbol": ticker,
            "from": start.isoformat(),
            "to": today.isoformat(),
            "token": FINNHUB_API_KEY,
        },
        timeout=10,
    )
    response.raise_for_status()

    data = response.json()

    cleaned = []
    for article in data[:limit]:
        headline = article.get("headline")
        url = article.get("url")
        source = article.get("source")
        datetime_value = article.get("datetime")

        if headline:
            cleaned.append(
                {
                    "headline": headline,
                    "url": url,
                    "source": source,
                    "datetime": datetime_value,
                }
            )

    return cleaned


def label_to_signed_score(label: str, score: float) -> float:
    upper = label.upper()

    if "POSITIVE" in upper:
        return score
    if "NEGATIVE" in upper:
        return -score
    return 0.0


def get_ticker_sentiment(ticker: str):
    articles = fetch_company_news(ticker)

    if not articles:
        return {
            "ticker": ticker,
            "sentiment_score": 0.0,
            "article_count": 0,
            "articles": [],
        }

    clf = get_sentiment_pipeline()
    headlines = [article["headline"] for article in articles]
    predictions = clf(headlines)

    scored_articles = []
    scores = []

    for article, pred in zip(articles, predictions):
        signed_score = label_to_signed_score(pred["label"], float(pred["score"]))
        scores.append(signed_score)

        scored_articles.append(
            {
                **article,
                "label": pred["label"],
                "score": round(signed_score, 4),
            }
        )

    avg_score = sum(scores) / len(scores) if scores else 0.0

    return {
        "ticker": ticker,
        "sentiment_score": round(avg_score, 4),
        "article_count": len(scored_articles),
        "articles": scored_articles,
    }
