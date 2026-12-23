"""Buy sharp dips in SPY while it is in an uptrend. Python standard library only.

The rules
  1. Buy at the close when SPY is above its 200-day average and its 2-day RSI is below 10.
  2. Sell at the first later close above the 5-day average. No stop loss.
  3. $10,000 start, all in, fractional shares, no borrowing. Idle cash earns nothing.
  4. 0.02% cost on every buy and every sell.
  5. Holding at the close before the ex-dividend date earns the dividend.

Run: python3 fetch_prices.py, then python3 backtest.py
Hypothetical results. Not investment advice.
"""
import csv
from datetime import date
from pathlib import Path

PRICES = Path(__file__).resolve().parent / "data" / "prices"
CASH, COST = 10_000.0, 0.0002
FIRST = 199                                     # the first day with a 200-day average


def load(symbol):
    with open(PRICES / f"{symbol}.csv", newline="") as f:
        return [(r["date"], float(r["open"]), float(r["close"]), float(r["dividend"] or 0)) for r in csv.DictReader(f)]


def average(closes, i, n):
    return sum(closes[i - n + 1:i + 1]) / n


def rsi(closes, n=2):
    """Wilder's RSI: the first value averages n changes, later ones smooth with 1/n."""
    out, up, down = [None] * len(closes), 0.0, 0.0
    for i in range(1, len(closes)):
        change = closes[i] - closes[i - 1]
        gain, loss = max(change, 0), max(-change, 0)
        if i <= n:
            up, down = up + gain / n, down + loss / n
        else:
            up, down = (up * (n - 1) + gain) / n, (down * (n - 1) + loss) / n
        if i >= n:
            out[i] = 50.0 if up + down == 0 else 100 * up / (up + down)
    return out


def signals(days, below=10):
    """[(buy day, sell day)] as positions in `days`. The sell day is None if the trade is still open."""
    closes = [d[2] for d in days]
    strength, trades, bought = rsi(closes), [], None
    for i in range(FIRST, len(days)):
        if bought is None:
            if strength[i] < below and closes[i] > average(closes, i, 200):
                bought = i
        elif closes[i] > average(closes, i, 5):
            trades.append((bought, i))
            bought = None
    return trades + ([(bought, None)] if bought is not None else [])


def simulate(days, trades, cost=COST, next_open=False):
    """Daily balance and the return of each finished trade. next_open=True trades one session later, at the open."""
    late, field = int(next_open), 1 if next_open else 2
    buys = {b + late for b, _ in trades}
    sells = {s + late for _, s in trades if s is not None}
    cash, shares, paid, returns, balance = CASH, 0.0, 0.0, [], []
    for i in range(FIRST, len(days)):
        day, _, close, dividend = days[i]
        cash += shares * dividend
        if i in sells and shares:
            cash += shares * days[i][field] * (1 - cost)
            shares = 0.0
            returns.append(cash / paid - 1)
        if i in buys:
            paid, shares, cash = cash, cash / (days[i][field] * (1 + cost)), 0.0
        balance.append((day, cash + shares * close))
    return balance, returns


def hold(days, cost=COST):
    """Buy the first close and keep it, dividends reinvested."""
    shares, balance = CASH / (days[FIRST][2] * (1 + cost)), []
    for i in range(FIRST, len(days)):
        if i > FIRST:
            shares *= 1 + days[i][3] / days[i][2]
        balance.append((days[i][0], shares * days[i][2]))
    return balance


def show(name, balance):
    years = (date.fromisoformat(balance[-1][0]) - date.fromisoformat(balance[0][0])).days / 365.25
    top, worst = CASH, 0.0
    for _, v in balance:
        top = max(top, v)
        worst = min(worst, v / top - 1)
    end = balance[-1][1]
    print(f"  {name:37} ${end:>9,.0f}  {100 * ((end / CASH) ** (1 / years) - 1):5.1f}% a year  worst drop {100 * worst:6.1f}%")


if __name__ == "__main__":
    spy = load("SPY")
    trades = signals(spy)
    balance, returns = simulate(spy, trades)
    print(f"$10,000 from {spy[FIRST][0]} to {spy[-1][0]}")
    show("Dip buying, 0.02% each way", balance)
    show("Dip buying, no costs", simulate(spy, trades, 0)[0])
    show("Dip buying, 0.10% each way", simulate(spy, trades, 0.001)[0])
    show("Dip buying, trading at the next open", simulate(spy, trades, next_open=True)[0])
    show("Dip buying, RSI below 5", simulate(spy, signals(spy, 5))[0])
    show("Just holding SPY", hold(spy))
    held = sum((s if s is not None else len(spy) - 1) - b for b, s in trades)
    print(f"{len(returns)} trades, {100 * sum(r > 0 for r in returns) / len(returns):.0f}% won, average {100 * sum(returns) / len(returns):.2f}%, "
          f"in the market {100 * held / (len(spy) - 1 - FIRST):.0f}% of the time")
