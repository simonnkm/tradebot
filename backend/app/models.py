from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from .db import Base
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func, Float

class Watchlist(Base):
    __tablename__ = "watchlists"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    stocks = relationship(
        "WatchlistStock",
        back_populates="watchlist",
        cascade="all, delete-orphan",
    )


class WatchlistStock(Base):
    __tablename__ = "watchlist_stocks"

    id = Column(Integer, primary_key=True, index=True)
    watchlist_id = Column(Integer, ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False)
    ticker = Column(String, nullable=False)

    watchlist = relationship("Watchlist", back_populates="stocks")

class TickerSnapshot(Base):
    __tablename__ = "ticker_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, nullable=False, index=True)
    price = Column(Float, nullable=True)
    prev_close = Column(Float, nullable=True)
    sentiment_score = Column(Float, nullable=True)
    article_count = Column(Integer, nullable=False, default=0)
    signal = Column(String, nullable=True)
    captured_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
