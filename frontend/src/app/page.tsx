"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

type Price = {
  ticker: string;
  price: number | null;
  prev_close?: number | null;
};

type Sentiment = {
  ticker: string;
  sentiment_score: number;
  article_count: number;
};

type HistoryPoint = {
  id: number;
  ticker: string;
  price: number | null;
  prev_close: number | null;
  sentiment_score: number | null;
  article_count: number;
  signal: string | null;
  captured_at: string | null;
};

type Watchlist = {
  id: number;
  name: string;
  tickers: string[];
  prices?: Price[];
  sentiment?: Sentiment[];
};

const API_BASE = "http://localhost:8000";

function getSentimentLabel(score: number) {
  if (score > 0.25) {
    return {
      label: "Bullish",
      className: "text-green-400 border-green-500",
    };
  }

  if (score < -0.25) {
    return {
      label: "Bearish",
      className: "text-red-400 border-red-500",
    };
  }

  return {
    label: "Neutral",
    className: "text-yellow-400 border-yellow-500",
  };
}

function getSignal(price?: Price, sentiment?: Sentiment) {
  if (!price || !sentiment || !price.prev_close || !price.price) {
    return { label: "—", className: "text-zinc-400 border-zinc-600" };
  }

  const change = (price.price - price.prev_close) / price.prev_close;

  if (change > 0 && sentiment.sentiment_score > 0.25) {
    return { label: "BUY", className: "text-green-400 border-green-500" };
  }

  if (change < 0 && sentiment.sentiment_score < -0.25) {
    return { label: "SELL", className: "text-red-400 border-red-500" };
  }

  return { label: "HOLD", className: "text-yellow-400 border-yellow-500" };
}

function formatChartTime(value: string | null) {
  if (!value) return "";
  const date = new Date(value);
  return `${date.getMonth() + 1}/${date.getDate()} ${date
    .getHours()
    .toString()
    .padStart(2, "0")}:${date.getMinutes().toString().padStart(2, "0")}`;
}

function getChartSummary(history: HistoryPoint[]) {
  if (history.length < 2) {
    return {
      text: "Not enough history yet.",
      className: "text-zinc-300 border-zinc-600",
    };
  }

  const first = history[0];
  const last = history[history.length - 1];

  const priceUp =
    first.price !== null &&
    last.price !== null &&
    last.price > first.price;

  const priceDown =
    first.price !== null &&
    last.price !== null &&
    last.price < first.price;

  const sentimentUp =
    first.sentiment_score !== null &&
    last.sentiment_score !== null &&
    last.sentiment_score > first.sentiment_score;

  const sentimentDown =
    first.sentiment_score !== null &&
    last.sentiment_score !== null &&
    last.sentiment_score < first.sentiment_score;

  if (priceUp && sentimentUp) {
    return {
      text: "Price and sentiment are both rising.",
      className: "text-green-400 border-green-500",
    };
  }

  if (priceDown && sentimentDown) {
    return {
      text: "Price and sentiment are both falling.",
      className: "text-red-400 border-red-500",
    };
  }

  if (priceUp && sentimentDown) {
    return {
      text: "Price is rising while sentiment is weakening.",
      className: "text-yellow-400 border-yellow-500",
    };
  }

  if (priceDown && sentimentUp) {
    return {
      text: "Price is falling while sentiment is improving.",
      className: "text-yellow-400 border-yellow-500",
    };
  }

  return {
    text: "Price and sentiment are mostly flat or mixed.",
    className: "text-zinc-300 border-zinc-600",
  };
}

export default function Home() {
  const [name, setName] = useState("");
  const [tickers, setTickers] = useState("");
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [editTickers, setEditTickers] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const [openChartWatchlistId, setOpenChartWatchlistId] = useState<number | null>(
    null
  );
  const [selectedTicker, setSelectedTicker] = useState<string>("");
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [snapshottingId, setSnapshottingId] = useState<number | null>(null);

  async function fetchPrices(id: number): Promise<Price[]> {
    try {
      const res = await fetch(`${API_BASE}/watchlists/${id}/prices`);
      if (!res.ok) return [];
      return await res.json();
    } catch {
      return [];
    }
  }

  async function fetchSentiment(id: number): Promise<Sentiment[]> {
    try {
      const res = await fetch(`${API_BASE}/watchlists/${id}/sentiment`);
      if (!res.ok) return [];
      return await res.json();
    } catch {
      return [];
    }
  }

  async function fetchHistory(ticker: string) {
    try {
      setLoadingHistory(true);
      const res = await fetch(`${API_BASE}/tickers/${ticker}/history`);
      if (!res.ok) {
        setHistory([]);
        return;
      }
      const data = await res.json();
      setHistory(data);
    } catch {
      setHistory([]);
    } finally {
      setLoadingHistory(false);
    }
  }

  async function fetchWatchlists() {
    try {
      setError("");
      const res = await fetch(`${API_BASE}/watchlists`);

      if (!res.ok) {
        setError("Failed to load watchlists");
        return;
      }

      const data: Watchlist[] = await res.json();

      const enriched = await Promise.all(
        data.map(async (watchlist) => {
          const [prices, sentiment] = await Promise.all([
            fetchPrices(watchlist.id),
            fetchSentiment(watchlist.id),
          ]);

          return {
            ...watchlist,
            prices,
            sentiment,
          };
        })
      );

      setWatchlists(enriched);
    } catch {
      setError("Failed to load watchlists");
    }
  }

  async function refreshPrices(id: number) {
    try {
      const res = await fetch(`${API_BASE}/watchlists/${id}/prices`);
      if (!res.ok) return;

      const prices = await res.json();

      setWatchlists((prev) =>
        prev.map((w) => (w.id === id ? { ...w, prices } : w))
      );
    } catch {
      setError("Failed to refresh prices");
    }
  }

  async function refreshSentiment(id: number) {
    try {
      const res = await fetch(`${API_BASE}/watchlists/${id}/sentiment`);
      if (!res.ok) return;

      const sentiment = await res.json();

      setWatchlists((prev) =>
        prev.map((w) => (w.id === id ? { ...w, sentiment } : w))
      );
    } catch {
      setError("Failed to refresh sentiment");
    }
  }

  async function saveSnapshot(id: number) {
    try {
      setError("");
      setSnapshottingId(id);

      const res = await fetch(`${API_BASE}/watchlists/${id}/snapshot`, {
        method: "POST",
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail || "Failed to save snapshot");
        return;
      }

      await Promise.all([refreshPrices(id), refreshSentiment(id)]);

      if (openChartWatchlistId === id && selectedTicker) {
        await fetchHistory(selectedTicker);
      }
    } catch {
      setError("Failed to save snapshot");
    } finally {
      setSnapshottingId(null);
    }
  }

  useEffect(() => {
    fetchWatchlists();
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);

    const tickerList = tickers
      .split(",")
      .map((ticker) => ticker.trim().toUpperCase())
      .filter(Boolean);

    try {
      const res = await fetch(`${API_BASE}/watchlists`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name,
          tickers: tickerList,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail || "Failed to create watchlist");
        return;
      }

      setName("");
      setTickers("");
      await fetchWatchlists();
    } catch {
      setError("Server error");
    } finally {
      setLoading(false);
    }
  }

  function startEdit(watchlist: Watchlist) {
    setEditingId(watchlist.id);
    setEditName(watchlist.name);
    setEditTickers(watchlist.tickers.join(", "));
    setError("");
  }

  function cancelEdit() {
    setEditingId(null);
    setEditName("");
    setEditTickers("");
    setSavingEdit(false);
  }

  async function handleSaveEdit(id: number) {
    setError("");
    setSavingEdit(true);

    const tickerList = editTickers
      .split(",")
      .map((ticker) => ticker.trim().toUpperCase())
      .filter(Boolean);

    try {
      const res = await fetch(`${API_BASE}/watchlists/${id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: editName,
          tickers: tickerList,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail || "Failed to update watchlist");
        return;
      }

      cancelEdit();
      await fetchWatchlists();

      if (openChartWatchlistId === id) {
        setOpenChartWatchlistId(null);
        setSelectedTicker("");
        setHistory([]);
      }
    } catch {
      setError("Server error");
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleDelete(id: number) {
    try {
      setError("");
      const res = await fetch(`${API_BASE}/watchlists/${id}`, {
        method: "DELETE",
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail || "Failed to delete watchlist");
        return;
      }

      if (editingId === id) {
        cancelEdit();
      }

      if (openChartWatchlistId === id) {
        setOpenChartWatchlistId(null);
        setSelectedTicker("");
        setHistory([]);
      }

      await fetchWatchlists();
    } catch {
      setError("Server error");
    }
  }

  async function openChart(watchlist: Watchlist) {
    setOpenChartWatchlistId(watchlist.id);

    const firstTicker = watchlist.tickers[0] || "";
    setSelectedTicker(firstTicker);

    if (firstTicker) {
      await fetchHistory(firstTicker);
    } else {
      setHistory([]);
    }
  }

  const chartData = history.map((point) => ({
    time: formatChartTime(point.captured_at),
    price: point.price,
    sentiment: point.sentiment_score,
  }));

  const chartSummary = getChartSummary(history);

  return (
    <main className="min-h-screen bg-black text-white p-8 max-w-5xl mx-auto">
      <h1 className="text-4xl font-bold mb-8">Trading Bot Watchlists</h1>

      <form
        onSubmit={handleSubmit}
        className="space-y-5 border border-zinc-700 rounded-2xl p-6 mb-10 bg-zinc-950"
        >
	<div>
          <label className="block mb-2 text-sm font-medium text-zinc-100">
            Watchlist Name
          </label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Example: AI Stocks"
            className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-3 text-white placeholder:text-zinc-500 outline-none focus:border-zinc-400"
          />
        </div>

        <div>
          <label className="block mb-2 text-sm font-medium text-zinc-100">
            Tickers
          </label>
          <input
            value={tickers}
            onChange={(e) => setTickers(e.target.value)}
            placeholder="AAPL, NVDA, TSLA"
            className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-3 text-white placeholder:text-zinc-500 outline-none focus:border-zinc-400"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-lg border border-zinc-500 px-4 py-2 text-white transition hover:bg-zinc-800 disabled:opacity-60"
        >
          {loading ? "Saving..." : "Create Watchlist"}
        </button>

        {error && <p className="text-sm text-red-400">{error}</p>}
      </form>

      <section>
        <h2 className="text-3xl font-semibold mb-5">Saved Watchlists</h2>

        <div className="space-y-4">
          {watchlists.length === 0 && (
            <p className="text-zinc-400">No watchlists yet.</p>
          )}

          {watchlists.map((watchlist) => {
            const isEditing = editingId === watchlist.id;
            const showChart = openChartWatchlistId === watchlist.id;

            return (
              <div
                key={watchlist.id}
                className="rounded-2xl border border-zinc-700 bg-zinc-950 p-5"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    {isEditing ? (
                      <div className="space-y-4">
                        <div>
                          <label className="block mb-2 text-sm font-medium text-zinc-100">
                            Watchlist Name
                          </label>
                          <input
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-3 text-white outline-none focus:border-zinc-400"
                          />
                        </div>

                        <div>
                          <label className="block mb-2 text-sm font-medium text-zinc-100">
                            Tickers
                          </label>
                          <input
                            value={editTickers}
                            onChange={(e) => setEditTickers(e.target.value)}
                            className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-3 text-white outline-none focus:border-zinc-400"
                          />
                        </div>
                      </div>
                    ) : (
                      <>
                        <h3 className="text-2xl font-semibold">{watchlist.name}</h3>

                        <div className="mt-4 space-y-3">
                          {watchlist.tickers.map((ticker) => {
                            const price = watchlist.prices?.find(
                              (p) => p.ticker === ticker
                            );
                            const sentiment = watchlist.sentiment?.find(
                              (s) => s.ticker === ticker
                            );

                            const sentimentInfo = sentiment
                              ? getSentimentLabel(sentiment.sentiment_score)
                              : null;

                            const signal = getSignal(price, sentiment);

                            return (
                              <div
                                key={ticker}
                                className="flex flex-wrap items-center gap-3 rounded-lg border border-zinc-800 px-3 py-2"
                              >
                                <div className="min-w-20 text-zinc-100 font-medium">
                                  {ticker}
                                </div>

                                <div className="min-w-24 text-zinc-300">
                                  {price?.price !== null &&
                                  price?.price !== undefined
                                    ? `$${price.price.toFixed(2)}`
                                    : "—"}
                                </div>

                                {sentimentInfo && (
                                  <span
                                    className={`rounded-full border px-2 py-1 text-xs font-medium ${sentimentInfo.className}`}
                                  >
                                    {sentimentInfo.label}
                                  </span>
                                )}

                                <span
                                  className={`rounded-full border px-2 py-1 text-xs font-bold ${signal.className}`}
                                >
                                  {signal.label}
                                </span>

                                {sentiment && (
                                  <span className="text-sm text-zinc-400">
                                    score {sentiment.sentiment_score.toFixed(2)} ·{" "}
                                    {sentiment.article_count} articles
                                  </span>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      </>
                    )}
                  </div>

                  <div className="flex flex-col gap-2">
                    {isEditing ? (
                      <>
                        <button
                          onClick={() => handleSaveEdit(watchlist.id)}
                          disabled={savingEdit}
                          className="rounded-lg border border-green-500 px-4 py-2 text-green-400 hover:bg-zinc-800 disabled:opacity-60"
                        >
                          {savingEdit ? "Saving..." : "Save"}
                        </button>

                        <button
                          onClick={cancelEdit}
                          className="rounded-lg border border-zinc-500 px-4 py-2 text-white hover:bg-zinc-800"
                        >
                          Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          onClick={() => refreshPrices(watchlist.id)}
                          className="rounded-lg border border-blue-500 px-4 py-2 text-blue-400 hover:bg-zinc-800"
                        >
                          Refresh Prices
                        </button>

                        <button
                          onClick={() => refreshSentiment(watchlist.id)}
                          className="rounded-lg border border-purple-500 px-4 py-2 text-purple-400 hover:bg-zinc-800"
                        >
                          Refresh Sentiment
                        </button>

                        <button
                          onClick={() => saveSnapshot(watchlist.id)}
                          disabled={snapshottingId === watchlist.id}
                          className="rounded-lg border border-emerald-500 px-4 py-2 text-emerald-400 hover:bg-zinc-800 disabled:opacity-60"
                        >
                          {snapshottingId === watchlist.id
                            ? "Saving Snapshot..."
                            : "Save Snapshot"}
                        </button>

                        <button
                          onClick={() => openChart(watchlist)}
                          className="rounded-lg border border-cyan-500 px-4 py-2 text-cyan-400 hover:bg-zinc-800"
                        >
                          View Chart
                        </button>

                        <button
                          onClick={() => startEdit(watchlist)}
                          className="rounded-lg border border-yellow-500 px-4 py-2 text-yellow-400 hover:bg-zinc-800"
                        >
                          Edit
                        </button>

                        <button
                          onClick={() => handleDelete(watchlist.id)}
                          className="rounded-lg border border-zinc-500 px-4 py-2 text-white hover:bg-zinc-800"
                        >
                          Delete
                        </button>
                      </>
                    )}
                  </div>
                </div>

                {showChart && !isEditing && (
                  <div className="mt-6 border-t border-zinc-800 pt-6">
                    <div className="flex flex-wrap items-center gap-3 mb-4">
                      <span className="text-sm text-zinc-300">Ticker:</span>
                      <select
                        value={selectedTicker}
                        onChange={async (e) => {
                          const ticker = e.target.value;
                          setSelectedTicker(ticker);
                          await fetchHistory(ticker);
                        }}
                        className="rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-white"
                      >
                        {watchlist.tickers.map((ticker) => (
                          <option key={ticker} value={ticker}>
                            {ticker}
                          </option>
                        ))}
                      </select>

                      <button
                        onClick={() => selectedTicker && fetchHistory(selectedTicker)}
                        className="rounded-lg border border-zinc-600 px-3 py-2 text-zinc-300 hover:bg-zinc-900"
                      >
                        Refresh Chart
                      </button>
                    </div>
<div
  className={`mb-4 rounded-xl border px-4 py-3 text-sm font-medium ${chartSummary.className}`}
>
  {chartSummary.text}
</div>
                    <div className="h-80 w-full">
                      {loadingHistory ? (
                        <div className="text-zinc-400">Loading chart...</div>
                      ) : history.length === 0 ? (
                        <div className="text-zinc-400">
                          No history yet. Save snapshots first.
                        </div>
                      ) : (
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={chartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                            <XAxis dataKey="time" stroke="#a1a1aa" />
                            <YAxis yAxisId="left" stroke="#60a5fa" />
                            <YAxis
                              yAxisId="right"
                              orientation="right"
                              stroke="#c084fc"
                            />
                            <Tooltip
                              contentStyle={{
                                backgroundColor: "#09090b",
                                border: "1px solid #3f3f46",
                                borderRadius: "12px",
                                color: "#fff",
                              }}
                            />
                            <Legend />
                            <Line
                              yAxisId="left"
                              type="monotone"
                              dataKey="price"
                              stroke="#60a5fa"
                              strokeWidth={2}
                              dot={false}
                              name="Price"
                            />
                            <Line
                              yAxisId="right"
                              type="monotone"
                              dataKey="sentiment"
                              stroke="#c084fc"
                              strokeWidth={2}
                              dot={false}
                              name="Sentiment"
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </main>
  );
}
