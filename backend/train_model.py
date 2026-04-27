import os
from typing import List

import pandas as pd
from sqlalchemy import text
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from app.db import engine


def load_dataset() -> pd.DataFrame:
    query = text("""
        SELECT
            s1.ticker,
            s1.captured_at,
            s1.price,
            s1.prev_close,
            s1.sentiment_score,
            s1.article_count,
            s1.signal,
            s2.price AS next_price
        FROM ticker_snapshots s1
        JOIN ticker_snapshots s2
          ON s1.ticker = s2.ticker
         AND s2.id = (
             SELECT s3.id
             FROM ticker_snapshots s3
             WHERE s3.ticker = s1.ticker
               AND s3.captured_at > s1.captured_at
             ORDER BY s3.captured_at ASC
             LIMIT 1
         )
        ORDER BY s1.ticker, s1.captured_at ASC
    """)

    with engine.connect() as conn:
        df = pd.read_sql(query, conn)

    return df


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df = df.dropna(subset=["price", "prev_close", "next_price", "sentiment_score"])

    df["daily_return"] = (df["price"] - df["prev_close"]) / df["prev_close"]
    df["target_up"] = (df["next_price"] > df["price"]).astype(int)

    signal_map = {"BUY": 1, "HOLD": 0, "SELL": -1}
    df["signal_num"] = df["signal"].map(signal_map).fillna(0)

    return df


def train_model(df: pd.DataFrame) -> None:
    feature_cols: List[str] = [
        "price",
        "prev_close",
        "daily_return",
        "sentiment_score",
        "article_count",
        "signal_num",
    ]

    X = df[feature_cols]
    y = df["target_up"]

    if len(df) < 10:
        print("Not enough rows yet for meaningful training.")
        print(df[feature_cols + ["target_up"]].tail())
        return

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)

    print("\nRows:", len(df))
    print("Train rows:", len(X_train))
    print("Test rows:", len(X_test))
    print("Accuracy:", round(accuracy_score(y_test, preds), 4))
    print("\nClassification report:\n")
    print(classification_report(y_test, preds))

    print("\nFeature coefficients:")
    for col, coef in zip(feature_cols, model.coef_[0]):
        print(f"{col}: {coef:.4f}")


def main():
    df = load_dataset()
    df = prepare_features(df)

    print("\nSample prepared dataset:\n")
    print(df.head())

    train_model(df)


if __name__ == "__main__":
    main()
