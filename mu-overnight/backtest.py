"""Own Micron (MU) only overnight: buy every close, sell the next open. Python standard library only.

The rules
  1. Buy at the official close with all the cash. Sell everything at the next official open.
  2. Repeat every session from January 3, 2007. $10,000 start, fractional shares, no borrowing.
  3. 0.02% cost on every buy and every sell.
  4. Holding at the close before the ex-dividend date earns the dividend.

Run: python3 fetch_prices.py, then python3 backtest.py
Hypothetical results. Not investment advice.
"""
import csv
from datetime import date
from pathlib import Path

PRICES = Path(__file__).resolve().parent / "data" / "prices"
CASH, COST = 10_000.0, 0.0002


def load(symbol):
    with open(PRICES / f"{symbol}.csv", newline="") as f:
        return [(r["date"], float(r["open"]), float(r["close"]), float(r["dividend"] or 0)) for r in csv.DictReader(f)]


def overnight(days, cost=COST):
    """Daily balance after each morning's sale."""
    cash, balance = CASH, [(days[0][0], CASH)]
    for (_, _, close, _), (day, next_open, _, dividend) in zip(days, days[1:]):
        shares = cash / (close * (1 + cost))
        cash = shares * (next_open * (1 - cost) + dividend)
        balance.append((day, cash))
    return balance


def daytime(days):
    """The opposite: buy every open, sell the same close. No costs."""
    cash, balance = CASH, [(days[0][0], CASH)]
    for day, open_, close, _ in days[1:]:
        cash *= close / open_
        balance.append((day, cash))
    return balance


def hold(days, cost=COST):
    """Buy the first close and keep it, dividends reinvested."""
    shares, balance = CASH / (days[0][2] * (1 + cost)), []
    for i, (day, _, close, dividend) in enumerate(days):
        if i:
            shares *= 1 + dividend / close
        balance.append((day, shares * close))
    return balance


def show(name, balance):
    years = (date.fromisoformat(balance[-1][0]) - date.fromisoformat(balance[0][0])).days / 365.25
    top, worst = CASH, 0.0
    for _, v in balance:
        top = max(top, v)
        worst = min(worst, v / top - 1)
    end = balance[-1][1]
    print(f"  {name:28} ${end:>13,.0f}  {100 * ((end / CASH) ** (1 / years) - 1):6.1f}% a year  worst drop {100 * worst:6.1f}%")


if __name__ == "__main__":
    mu, spy = load("MU"), load("SPY")
    print(f"$10,000 from {mu[0][0]} to {mu[-1][0]}, {len(mu) - 1:,} nights")
    show("Overnight, 0.02% each way", overnight(mu))
    show("Overnight, no costs", overnight(mu, 0))
    show("Overnight, 0.05% each way", overnight(mu, 0.0005))
    show("Just holding MU", hold(mu))
    show("Daytime only, no costs", daytime(mu))
    show("Just holding SPY", hold(spy))
    print("\nStarting in January of each year instead:")
    wins = 0
    for year in range(2008, 2026):
        later = [d for d in mu if d[0] >= f"{year}-01-01"]
        a, b = overnight(later)[-1][1], hold(later)[-1][1]
        wins += a > b
        print(f"  {year}  overnight ${a:>11,.0f}   holding ${b:>11,.0f}")
    print(f"Overnight beat holding from {wins} of 18 starting years")
