from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from .services.stock_service import get_stock_price
from .db import Base, engine, get_db
from .schemas import WatchlistCreate, WatchlistUpdate, WatchlistResponse
from .services.sentiment_service import get_ticker_sentiment
from .models import Watchlist, WatchlistStock, TickerSnapshot
import asyncio
from .services.candle_service import fetch_stock_candles

app = FastAPI(title="Trading Bot API")

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def to_watchlist_response(watchlist: Watchlist) -> WatchlistResponse:
    return WatchlistResponse(
        id=watchlist.id,
        name=watchlist.name,
        tickers=[stock.ticker for stock in watchlist.stocks],
    )

def compute_signal(price_data, sentiment_data) -> str:
    if not price_data or not sentiment_data:
        return "HOLD"

    price = price_data.get("price")
    prev_close = price_data.get("prev_close")
    sentiment_score = sentiment_data.get("sentiment_score")

    if price is None or prev_close in (None, 0) or sentiment_score is None:
        return "HOLD"

    change = (price - prev_close) / prev_close

    if change > 0 and sentiment_score > 0.25:
        return "BUY"
    if change < 0 and sentiment_score < -0.25:
        return "SELL"
    return "HOLD"

@app.get("/")
def read_root() -> dict:
    return {"message": "Trading Bot API is running"}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/watchlists", response_model=WatchlistResponse)
def create_watchlist(
    payload: WatchlistCreate,
    db: Session = Depends(get_db)
) -> WatchlistResponse:
    existing = db.query(Watchlist).filter(Watchlist.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Watchlist name already exists")

    watchlist = Watchlist(name=payload.name)
    db.add(watchlist)
    db.flush()

    for ticker in payload.tickers:
        db.add(
            WatchlistStock(
                watchlist_id=watchlist.id,
                ticker=ticker,
            )
        )

    db.commit()

    created_watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist.id)
        .first()
    )

    return to_watchlist_response(created_watchlist)


@app.get("/watchlists", response_model=List[WatchlistResponse])
def get_watchlists(db: Session = Depends(get_db)) -> List[WatchlistResponse]:
    watchlists = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .order_by(Watchlist.id.desc())
        .all()
    )

    return [to_watchlist_response(watchlist) for watchlist in watchlists]


@app.get("/watchlists/{watchlist_id}", response_model=WatchlistResponse)
def get_watchlist(watchlist_id: int, db: Session = Depends(get_db)) -> WatchlistResponse:
    watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    return to_watchlist_response(watchlist)


@app.put("/watchlists/{watchlist_id}", response_model=WatchlistResponse)
def update_watchlist(
    watchlist_id: int,
    payload: WatchlistUpdate,
    db: Session = Depends(get_db)
) -> WatchlistResponse:
    watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    existing_name = (
        db.query(Watchlist)
        .filter(Watchlist.name == payload.name, Watchlist.id != watchlist_id)
        .first()
    )
    if existing_name:
        raise HTTPException(status_code=400, detail="Watchlist name already exists")

    watchlist.name = payload.name

    db.query(WatchlistStock).filter(WatchlistStock.watchlist_id == watchlist_id).delete()

    for ticker in payload.tickers:
        db.add(
            WatchlistStock(
                watchlist_id=watchlist_id,
                ticker=ticker,
            )
        )

    db.commit()

    updated_watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    return to_watchlist_response(updated_watchlist)


@app.delete("/watchlists/{watchlist_id}")
def delete_watchlist(watchlist_id: int, db: Session = Depends(get_db)) -> dict:
    watchlist = db.query(Watchlist).filter(Watchlist.id == watchlist_id).first()

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    db.delete(watchlist)
    db.commit()

    return {"message": "Watchlist deleted successfully"}

@app.get("/watchlists/{watchlist_id}/prices")
def get_watchlist_prices(watchlist_id: int, db: Session = Depends(get_db)):
    watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    prices = []

    for stock in watchlist.stocks:
        prices.append(get_stock_price(stock.ticker))

    return prices

@app.get("/watchlists/{watchlist_id}/sentiment")
def get_watchlist_sentiment(watchlist_id: int, db: Session = Depends(get_db)):
    watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    results = []
    for stock in watchlist.stocks:
        results.append(get_ticker_sentiment(stock.ticker))

    return results


@app.get("/tickers/{ticker}/sentiment")
def get_single_ticker_sentiment(ticker: str):
    return get_ticker_sentiment(ticker.upper())

@app.post("/watchlists/{watchlist_id}/snapshot")
def create_watchlist_snapshot(watchlist_id: int, db: Session = Depends(get_db)):
    watchlist = (
        db.query(Watchlist)
        .options(joinedload(Watchlist.stocks))
        .filter(Watchlist.id == watchlist_id)
        .first()
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    saved = []

    for stock in watchlist.stocks:
        price_data = get_stock_price(stock.ticker)
        sentiment_data = get_ticker_sentiment(stock.ticker)
        signal = compute_signal(price_data, sentiment_data)

        snapshot = TickerSnapshot(
            ticker=stock.ticker,
            price=price_data.get("price"),
            prev_close=price_data.get("prev_close"),
            sentiment_score=sentiment_data.get("sentiment_score"),
            article_count=sentiment_data.get("article_count", 0),
            signal=signal,
        )

        db.add(snapshot)
        saved.append({
            "ticker": stock.ticker,
            "price": price_data.get("price"),
            "prev_close": price_data.get("prev_close"),
            "sentiment_score": sentiment_data.get("sentiment_score"),
            "article_count": sentiment_data.get("article_count", 0),
            "signal": signal,
        })

    db.commit()
    return saved

@app.get("/tickers/{ticker}/history")
def get_ticker_history(ticker: str, db: Session = Depends(get_db)):
    snapshots = (
        db.query(TickerSnapshot)
        .filter(TickerSnapshot.ticker == ticker.upper())
        .order_by(TickerSnapshot.captured_at.asc())
        .limit(100)
        .all()
    )

    return [
        {
            "id": s.id,
            "ticker": s.ticker,
            "price": s.price,
            "prev_close": s.prev_close,
            "sentiment_score": s.sentiment_score,
            "article_count": s.article_count,
            "signal": s.signal,
            "captured_at": s.captured_at,
        }
        for s in snapshots
    ]

async def snapshot_loop():
    while True:
        print("📸 Taking snapshot...")

        db = next(get_db())

        watchlists = db.query(Watchlist).options(joinedload(Watchlist.stocks)).all()

        for watchlist in watchlists:
            for stock in watchlist.stocks:
                price_data = get_stock_price(stock.ticker)
                sentiment_data = get_ticker_sentiment(stock.ticker)

                signal = compute_signal(price_data, sentiment_data)

                snapshot = TickerSnapshot(
                    ticker=stock.ticker,
                    price=price_data.get("price"),
                    prev_close=price_data.get("prev_close"),
                    sentiment_score=sentiment_data.get("sentiment_score"),
                    article_count=sentiment_data.get("article_count", 0),
                    signal=signal,
                )

                db.add(snapshot)

        db.commit()
        db.close()

        await asyncio.sleep(600)  # every 10 minutes

@app.on_event("startup")
async def start_background_tasks():
    asyncio.create_task(snapshot_loop())

@app.get("/tickers/{ticker}/dataset")
def get_ticker_dataset(ticker: str, db: Session = Depends(get_db)):
    snapshots = (
        db.query(TickerSnapshot)
        .filter(TickerSnapshot.ticker == ticker.upper())
        .order_by(TickerSnapshot.captured_at.asc())
        .all()
    )

    rows = []

    for i in range(len(snapshots) - 1):
        current = snapshots[i]
        nxt = snapshots[i + 1]

        if current.price is None or current.prev_close in (None, 0):
            continue
        if nxt.price is None:
            continue

        daily_return = (current.price - current.prev_close) / current.prev_close

        rows.append(
            {
                "ticker": current.ticker,
                "captured_at": current.captured_at.isoformat() if current.captured_at else None,
                "price": current.price,
                "prev_close": current.prev_close,
                "daily_return": daily_return,
                "sentiment_score": current.sentiment_score,
                "article_count": current.article_count,
                "signal": current.signal,
                "next_price": nxt.price,
                "target_up": 1 if nxt.price > current.price else 0,
            }
        )

    return rows

@app.get("/tickers/{ticker}/historical-dataset")
def get_historical_dataset(
    ticker: str,
    resolution: str = "60",
    days_back: int = 30,
):
    candles = fetch_stock_candles(
        ticker=ticker.upper(),
        resolution=resolution,
        days_back=days_back,
    )

    rows = []

    for i in range(1, len(candles) - 1):
        prev_candle = candles[i - 1]
        current = candles[i]
        nxt = candles[i + 1]

        if prev_candle["close"] in (None, 0):
            continue
        if current["open"] in (None, 0) or current["close"] is None:
            continue
        if nxt["close"] is None:
            continue

        intraday_return = (current["close"] - current["open"]) / current["open"]
        prev_close_return = (current["close"] - prev_candle["close"]) / prev_candle["close"]
        high_low_range = (current["high"] - current["low"]) / current["open"]

        rows.append(
            {
                "ticker": current["ticker"],
                "timestamp": current["timestamp"],
                "open": current["open"],
                "high": current["high"],
                "low": current["low"],
                "close": current["close"],
                "volume": current["volume"],
                "intraday_return": intraday_return,
                "prev_close_return": prev_close_return,
                "high_low_range": high_low_range,
                "next_close": nxt["close"],
                "target_up": 1 if nxt["close"] > current["close"] else 0,
            }
        )

    return rows
