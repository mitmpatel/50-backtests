"""Download daily prices for MU and SPY from Yahoo (free and unofficial, so they can change).
Run: pip install yfinance==1.8.0 && python3 fetch_prices.py"""
from pathlib import Path
import yfinance as yf

PRICES = Path(__file__).resolve().parent / "data" / "prices"
PRICES.mkdir(parents=True, exist_ok=True)
for symbol in ("MU", "SPY"):
    d = yf.Ticker(symbol).history(start="2007-01-01", end="2026-12-19", auto_adjust=False, actions=True, raise_errors=True)
    d.index = d.index.strftime("%Y-%m-%d")
    d.index.name = "date"
    d = d.rename(columns={"Open": "open", "Close": "close", "Dividends": "dividend"})
    d[["open", "close", "dividend"]].to_csv(PRICES / f"{symbol}.csv", float_format="%.10g")
    print(symbol, len(d), "days")
