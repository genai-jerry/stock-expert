"""Zerodha MCP — wraps Kite Connect for live quotes + historical performance.

Mock returns deterministic, plausible numbers per ticker so the graph can run
without credentials.
"""

from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta
from typing import Any, Dict, List

from ..config import get_settings


def get_stock_snapshot(ticker: str) -> Dict[str, Any]:
    """Return a snapshot dict with price, day change, 1m/6m/1y returns, and
    a small history series suitable for plotting.
    """
    settings = get_settings()
    if settings.use_real_zerodha and settings.kite_api_key and settings.kite_access_token:
        try:
            return _real_snapshot(ticker, settings)
        except Exception as e:
            return _mock_snapshot(ticker, error=str(e))
    return _mock_snapshot(ticker)


def _real_snapshot(ticker: str, settings) -> Dict[str, Any]:
    from kiteconnect import KiteConnect

    kite = KiteConnect(api_key=settings.kite_api_key)
    kite.set_access_token(settings.kite_access_token)

    # Zerodha symbols are typically "NSE:TICKER". We try a couple of exchanges.
    candidates = [f"NSE:{ticker}", f"BSE:{ticker}"]
    quote = kite.quote(candidates)
    instrument_key, payload = next(iter(quote.items()))
    last_price = payload["last_price"]
    ohlc = payload.get("ohlc", {})
    prev_close = ohlc.get("close", last_price)
    day_change_pct = ((last_price - prev_close) / prev_close * 100) if prev_close else 0.0

    # Historical data needs the instrument token.
    inst_token = payload.get("instrument_token")
    history: List[Dict[str, Any]] = []
    one_m = six_m = one_y = 0.0
    if inst_token:
        today = date.today()
        candles = kite.historical_data(
            inst_token,
            from_date=today - timedelta(days=400),
            to_date=today,
            interval="day",
        )
        if candles:
            history = [
                {"date": str(c["date"].date()), "close": float(c["close"])}
                for c in candles[-90:]
            ]
            closes = [c["close"] for c in candles]
            one_m = _pct_change(closes, 22)
            six_m = _pct_change(closes, 130)
            one_y = _pct_change(closes, 250)

    return {
        "ticker": ticker,
        "exchange": instrument_key.split(":")[0],
        "last_price": round(last_price, 2),
        "day_change_pct": round(day_change_pct, 2),
        "return_1m_pct": round(one_m, 2),
        "return_6m_pct": round(six_m, 2),
        "return_1y_pct": round(one_y, 2),
        "currency": "INR",
        "history": history,
        "source": "kite",
    }


def _pct_change(closes: List[float], lookback: int) -> float:
    if len(closes) <= lookback:
        return 0.0
    past = closes[-(lookback + 1)]
    now = closes[-1]
    return (now - past) / past * 100 if past else 0.0


# ---------- mock ----------


def _mock_snapshot(ticker: str, error: str | None = None) -> Dict[str, Any]:
    """Deterministic but ticker-flavoured numbers, plus a 90-day price series."""
    seed = int(hashlib.sha1(ticker.encode()).hexdigest(), 16)
    base_price = 50 + (seed % 500)  # 50..549
    day_change = ((seed >> 4) % 600 - 300) / 100.0  # -3.00 .. +3.00 %
    r_1m = ((seed >> 8) % 2000 - 800) / 100.0  # -8 .. +12 %
    r_6m = ((seed >> 12) % 5000 - 1500) / 100.0  # -15 .. +35 %
    r_1y = ((seed >> 16) % 9000 - 3000) / 100.0  # -30 .. +60 %

    # Build a plausible 90-day price walk ending near base_price.
    history: List[Dict[str, Any]] = []
    price = base_price / (1 + r_6m / 100.0 / 2)
    today = date.today()
    for i in range(90, 0, -1):
        wiggle = math.sin((seed + i) / 7.0) * (base_price * 0.01)
        drift = (base_price - price) * 0.04
        price = max(1.0, price + drift + wiggle)
        history.append(
            {"date": str(today - timedelta(days=i)), "close": round(price, 2)}
        )

    snapshot = {
        "ticker": ticker,
        "exchange": "MOCK",
        "last_price": round(base_price, 2),
        "day_change_pct": round(day_change, 2),
        "return_1m_pct": round(r_1m, 2),
        "return_6m_pct": round(r_6m, 2),
        "return_1y_pct": round(r_1y, 2),
        "currency": "USD",
        "history": history,
        "source": "mock",
    }
    if error:
        snapshot["error"] = error
    return snapshot
