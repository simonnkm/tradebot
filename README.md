Trading Bot / Trading Analytics App

A full-stack stock analysis app built with Next.js and FastAPI. Users can create watchlists, fetch stock prices, analyze news sentiment, save historical snapshots, and view price/sentiment charts.

Features:
- Create, edit, and delete stock watchlists
- Fetch live stock quote data
- Run headline sentiment analysis
- Generate simple BUY/HOLD/SELL signals
- Save snapshots over time
- View historical price and sentiment charts
- Early ML pipeline for experimenting with price movement prediction

Tech stack:
- Next.js
- TypeScript
- Tailwind CSS
- FastAPI
- SQLite
- SQLAlchemy
- scikit-learn
- Hugging Face Transformers
- Finnhub API
- Recharts

How to run:

Backend:
```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn app.main:app
```

Frontend:
```
cd frontend
npm install
npm run dev
```

Notes:
This is an experimental project for learning full-stack development, data pipelines, sentiment analysis, and ML-based market research. It is not financial advice and does not place trades.
