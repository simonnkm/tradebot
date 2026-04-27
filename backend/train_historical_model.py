import pandas as pd
import requests
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

API_BASE = "http://localhost:8000"


def load_ticker_dataset(ticker: str, resolution: str = "60", days_back: int = 30) -> pd.DataFrame:
    url = f"{API_BASE}/tickers/{ticker}/historical-dataset"
    response = requests.get(
        url,
        params={
            "resolution": resolution,
            "days_back": days_back,
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return pd.DataFrame(data)


def load_multi_ticker_dataset(tickers: list[str]) -> pd.DataFrame:
    frames = []

    for ticker in tickers:
        df = load_ticker_dataset(ticker)
        if not df.empty:
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)


def train_model(df: pd.DataFrame) -> None:
    if df.empty:
        print("No data returned.")
        return

    feature_cols = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "intraday_return",
        "prev_close_return",
        "high_low_range",
    ]

    X = df[feature_cols]
    y = df["target_up"]

    print("\nDataset size:", len(df))
    print("\nTarget distribution:")
    print(y.value_counts(dropna=False).sort_index())

    if y.nunique() < 2:
        print("\nNeed both classes to train.")
        return

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.3,
        random_state=42,
        stratify=y,
    )

    model = LogisticRegression(max_iter=2000)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)

    print("\nAccuracy:", round(accuracy_score(y_test, preds), 4))
    print("\nClassification report:\n")
    print(classification_report(y_test, preds))

    print("\nFeature coefficients:")
    for col, coef in zip(feature_cols, model.coef_[0]):
        print(f"{col}: {coef:.4f}")


def main():
    tickers = ["AAPL", "NVDA", "TSLA"]
    df = load_multi_ticker_dataset(tickers)

    print("\nSample dataset:\n")
    print(df.head())

    train_model(df)


if __name__ == "__main__":
    main()
