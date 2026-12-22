#!/usr/bin/env python3
"""Space portfolio backtest. Python standard library only.

The rules
  1. Companies: the US or Canadian listed names in the newest public SEC holdings filing
     of the fund that follows the space index. Names only, never its weights.
  2. "Pure" space companies share 80%, "diversified" ones 20%.
  3. Inside a group, weight follows market value, with a cap: 6% of the group (pure) or
     12% (diversified). What is cut off goes to the others in proportion. If a group has
     too few names for that, its cap is 1 / number of names.
  4. From 2026-05-15 a pure company worth $100 billion or more may take 18.75% of the group.
  5. Rebalance at the open of the first session of Feb, May, Aug and Nov (next session if
     the exchange of a stock we trade is closed). 0.02% cost on every buy and sell.
     Dividends wait in cash. A stock that stops trading is sold at its last close.

No look-ahead: a decision on day D uses only filings and share counts published before D
and the close before D. Trades fill at D's open.

Files (folder data/)
  members.csv        public_date, as_of, symbol
  symbol_groups.csv  symbol, valid_from, group
  shares.csv         symbol, public_date, as_of, shares
  splits.csv         symbol, date, price_factor, share_factor
  prices/SYMBOL.csv  date, open, high, low, close, volume, dividend   (adjusted for splits)
  fx/CAD.csv         date, usd_per_unit                               (for SYMBOL.TO)

Run:  python3 fetch_prices.py, then python3 backtest.py
Hypothetical results. Not investment advice.
"""
import csv, math, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date
from pathlib import Path

START, CASH, COST = "2020-08-03", 10000.0, 0.0002
SHARE = {"pure": 0.80, "diversified": 0.20}
CAP = {"pure": 0.06, "diversified": 0.12}
GIANT_FROM, GIANT_VALUE, GIANT_CAP = "2026-05-15", 100e9, 0.1875
LEFT_OUT = {"SOLS"}                      # no space revenue


class Data:
    def __init__(self, folder):
        folder = Path(folder)
        rows = lambda name: list(csv.DictReader(open(folder / name, newline="")))
        self.members, self.groups = defaultdict(list), defaultdict(list)
        self.shares, self.splits = defaultdict(list), defaultdict(list)
        for r in rows("members.csv"):
            self.members[r["public_date"]].append(r["symbol"])
        for r in rows("symbol_groups.csv"):
            self.groups[r["symbol"]].append((r["valid_from"], r["group"]))
        for r in rows("shares.csv"):
            self.shares[r["symbol"]].append((r["public_date"], r["as_of"], float(r["shares"])))
        for r in rows("splits.csv"):
            self.splits[r["symbol"]].append((r["date"], float(r["price_factor"]), float(r["share_factor"])))
        fx = [(r["date"], float(r["usd_per_unit"])) for r in rows("fx/CAD.csv")]
        self.fx_days, self.fx_rates = [d for d, _ in fx], [x for _, x in fx]
        self.bars, self.days = {}, {}
        for path in (folder / "prices").glob("*.csv"):
            bars = {r["date"]: (float(r["open"]), float(r["close"]), float(r["dividend"] or 0))
                    for r in csv.DictReader(open(path, newline=""))}
            self.bars[path.stem], self.days[path.stem] = bars, sorted(bars)
        self.calendar = self.days["SPY"]

    def fx(self, symbol, day):
        return self.fx_rates[bisect_right(self.fx_days, day) - 1] if symbol.endswith(".TO") else 1.0

    def last_bar_before(self, symbol, day):
        i = bisect_left(self.days[symbol], day)
        return self.days[symbol][i - 1] if i else None

    def open(self, symbol, day):
        """Open in dollars, at the last exchange rate published before the day."""
        rate = self.fx_rates[bisect_left(self.fx_days, day) - 1] if symbol.endswith(".TO") else 1.0
        return self.bars[symbol][day][0] * rate

    def close(self, symbol, day):
        """Close in dollars on `day`, or the last one before it."""
        seen = self.days[symbol][bisect_right(self.days[symbol], day) - 1]
        return self.bars[symbol][seen][1] * self.fx(symbol, day)

    def ended(self, symbol, day):
        return self.days[symbol][-1] < day

    def market_value(self, symbol, day):
        """Newest share count public before `day` x the close before `day`, in dollars."""
        counts = [c for c in self.shares[symbol] if c[0] < day]
        prior = self.last_bar_before(symbol, day)
        if not counts or not prior:
            return None
        _, as_of, shares = max(counts)
        price = self.bars[symbol][prior][1] * self.fx(symbol, prior)
        for when, price_factor, share_factor in self.splits[symbol]:
            if as_of < when < day:
                shares *= share_factor   # the count is from before the split
            if when > prior:
                price *= price_factor    # undo later splits: the price as it was quoted then
        return shares * price


def capped(values, caps):
    """Weights in proportion to value. Anything over its cap is cut; the rest share it out."""
    fixed = {}
    while True:
        free = {s: v for s, v in values.items() if s not in fixed}
        room, total = 1 - sum(fixed.values()), sum(free.values())
        over = [s for s, v in free.items() if room * v / total > caps[s] + 1e-12]
        if not over:
            return {**fixed, **{s: room * v / total for s, v in free.items()}}
        fixed.update({s: caps[s] for s in over})
        if len(fixed) == len(values):
            return fixed


def target_weights(data, day, skip=()):
    filing = max(d for d in data.members if d < day)
    groups = {"pure": {}, "diversified": {}}
    for symbol in data.members[filing]:
        if symbol in LEFT_OUT or symbol in skip or data.ended(symbol, day):
            continue
        value = data.market_value(symbol, day)
        if value is None:
            print("  no market value:", day, symbol)
            continue
        groups[max(g for g in data.groups[symbol] if g[0] <= day)[1]][symbol] = value
    weights = {}
    for name, values in groups.items():
        cap = max(CAP[name], 1 / len(values))
        giant = name == "pure" and day >= GIANT_FROM
        caps = {s: max(cap, GIANT_CAP) if giant and v >= GIANT_VALUE else cap for s, v in values.items()}
        weights.update({s: SHARE[name] * w for s, w in capped(values, caps).items()})
    return weights


def rebalance_days(data, start, end):
    """First session of Feb, May, Aug and Nov."""
    first = {}
    for d in data.calendar:
        if d[5:7] in ("02", "05", "08", "11"):
            first.setdefault(d[:7], d)
    return [d for d in first.values() if start <= d <= end]


def simulate(data, start=START, end=None, cost=COST, skip=(), weigh=target_weights):
    """Returns daily value [(day, dollars)], trades, target weights by day, and what is held at the end."""
    end = end or data.calendar[-1]
    due = set(rebalance_days(data, start, end))
    cash, units, pending = CASH, {}, False
    daily, trades, targets = [], [], {}
    for day in (d for d in data.calendar if start <= d <= end):
        for s in [s for s in units if data.ended(s, day)]:           # bought out or bankrupt
            last = data.days[s][-1]
            amount = units.pop(s)
            cash += amount * data.close(s, last) * (1 - cost)
            trades.append((day, s, "END", amount, data.close(s, last)))
        for s, n in units.items():                                   # held overnight: gets the dividend
            if day in data.bars[s]:
                cash += n * data.bars[s][day][2] * data.fx(s, day)
        pending = pending or day in due
        if pending:
            weights = weigh(data, day, skip)
            if all(day in data.bars[s] for s in {*weights, *units}):  # every exchange open?
                pending = False
                targets[day] = weights
                price = {s: data.open(s, day) for s in {*weights, *units}}
                value = cash + sum(n * price[s] for s, n in units.items())
                fee = 0.0
                for _ in range(50):                                  # leave exactly enough for the fee
                    want = {s: weights.get(s, 0) * (value - fee) / price[s] for s in price}
                    fee = cost * sum(abs(want[s] - units.get(s, 0)) * price[s] for s in price)
                for s in sorted(price):
                    change = want[s] - units.get(s, 0)
                    if abs(change) * price[s] > 0.005:
                        trades.append((day, s, "BUY" if change > 0 else "SELL", abs(change), price[s]))
                cash = value - fee - sum(want[s] * price[s] for s in price)
                units = {s: n for s, n in want.items() if n > 1e-12}
        daily.append((day, cash + sum(n * data.close(s, day) for s, n in units.items())))
    held = {s: n * data.close(s, end) / daily[-1][1] for s, n in units.items()}
    return daily, trades, targets, {**held, "cash": cash / daily[-1][1]}


def hold(data, symbol, start=START, end=None):
    """Buy one fund at the first open and keep it. No cost; dividends reinvested at the close."""
    days = [d for d in data.calendar if start <= d <= (end or data.calendar[-1])]
    units, daily = CASH / data.open(symbol, days[0]), []
    for day in days:
        _, close, dividend = data.bars[symbol][day]
        if day != days[0]:
            units *= 1 + dividend / close
        daily.append((day, units * close))
    return daily


def stats(daily):
    values = [CASH] + [v for _, v in daily]
    moves = [b / a - 1 for a, b in zip(values, values[1:])]
    mean = sum(moves) / len(moves)
    spread = math.sqrt(sum((m - mean) ** 2 for m in moves) / (len(moves) - 1))
    years = (date.fromisoformat(daily[-1][0]) - date.fromisoformat(daily[0][0])).days / 365.25
    top, worst = 0, 0
    for v in values:
        top = max(top, v)
        worst = min(worst, v / top - 1)
    return {"end": values[-1], "per year": 100 * ((values[-1] / CASH) ** (1 / years) - 1),
            "worst drop": 100 * worst, "sharpe": mean / spread * math.sqrt(252)}


def by_year(daily):
    last = {d[:4]: v for d, v in daily}
    before, out = CASH, {}
    for year, value in last.items():
        out[year], before = 100 * (value / before - 1), value
    return out


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    data = Data(root / "data")
    daily, trades, targets, held = simulate(data)
    runs = {"Space portfolio": daily, "SPY": hold(data, "SPY"), "QQQ": hold(data, "QQQ"), "UFO": hold(data, "UFO")}
    print(f"$10,000 from {daily[0][0]} to {daily[-1][0]}")
    for name, series in runs.items():
        s = stats(series)
        print(f"  {name:16} ${s['end']:>9,.0f}  {s['per year']:5.1f}% a year  worst drop {s['worst drop']:6.1f}%"
              f"  Sharpe {s['sharpe']:.2f}")
    print("By year:", "  ".join(f"{y} {r:+.1f}%" for y, r in by_year(daily).items()))
    starts = [d for d in rebalance_days(data, START, daily[-1][0])
              if (date.fromisoformat(daily[-1][0]) - date.fromisoformat(d)).days >= 365]
    wins = sum(simulate(data, d)[0][-1][1] > hold(data, "SPY", d)[-1][1] for d in starts)
    print(f"Ahead of SPY from {wins} of {len(starts)} quarterly starts (all share one end date)")
    print("Held now:", ", ".join(f"{s} {100 * w:.1f}%" for s, w in sorted(held.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
