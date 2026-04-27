from pydantic import BaseModel, field_validator
from typing import List


class WatchlistBase(BaseModel):
    name: str
    tickers: List[str]

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty")
        return value

    @field_validator("tickers")
    @classmethod
    def validate_tickers(cls, value: List[str]) -> List[str]:
        cleaned = []
        seen = set()

        for ticker in value:
            t = ticker.strip().upper()
            if t and t not in seen:
                cleaned.append(t)
                seen.add(t)

        if not cleaned:
            raise ValueError("At least one ticker is required")

        return cleaned


class WatchlistCreate(WatchlistBase):
    pass


class WatchlistUpdate(WatchlistBase):
    pass


class WatchlistResponse(BaseModel):
    id: int
    name: str
    tickers: List[str]

    class Config:
        from_attributes = True
