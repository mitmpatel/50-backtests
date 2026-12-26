#!/usr/bin/env python3
"""Cybersecurity portfolio backtest. Python standard library only.

The rules
  1. Companies: the US-listed names in the newest public SEC holdings filing of the fund that
     follows the cybersecurity index. Names only, never its weights.
  2. Size: average dollars traded a day over 63 sessions until 2022-09-18, market value after that.
  3. Weight follows size, with the index's limits on the day:
       until 2024-06-23   five biggest up to 6%, the rest up to 3%
       from 2024-06-24    five biggest up to 8%, the rest up to 4%
       from 2026-03-23    the same for core security companies; complementary ones up to 2%
     What is cut off goes to the others in proportion. If there are too few names for the lower
     limit, they share equally. No weight under 0.25% from 2022-09-19, or 0.10% from 2025-12-22.
  4. Rebalance at the open of the first session of March, June, September and December.
     0.02% cost on every buy and sell. Dividends wait in cash. A company that is bought out is
     sold at its last close.

No look-ahead: a decision on day D uses only filings and share counts published before D
and prices before D. Trades fill at D's open.

Run:  python3 fetch_prices.py, then python3 backtest.py
Hypothetical results. Not investment advice.
"""
import csv, math, sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date
from pathlib import Path

START, CASH, COST = "2019-12-02", 10000.0, 0.0002
MONTHS, TOP, WINDOW = ("03", "06", "09", "12"), 5, 63
# in force from, size, limit for the five biggest, limit for the rest, smallest weight
RULES = [("2025-12-22", "value", 0.08, 0.04, 0.0010), ("2024-06-24", "value", 0.08, 0.04, 0.0025),
         ("2022-09-19", "value", 0.06, 0.03, 0.0025), ("", "volume", 0.06, 0.03, 0.0)]
GROUPS_FROM, COMPLEMENTARY_CAP = "2026-03-23", 0.02


class Data:
    def __init__(self, folder):
        folder = Path(folder)
        rows = lambda name: list(csv.DictReader(open(folder / name, newline="")))
        self.members, self.shares, self.splits = defaultdict(list), defaultdict(list), defaultdict(list)
        self.groups = {r["symbol"]: r["group"] for r in rows("symbol_groups.csv")}
        for r in rows("members.csv"):
            self.members[r["public_date"]].append(r["symbol"])
        for r in rows("shares.csv"):
            self.shares[r["symbol"]].append((r["public_date"], r["as_of"], float(r["shares"])))
        for r in rows("splits.csv"):
            self.splits[r["symbol"]].append((r["date"], float(r["price_factor"]), float(r["share_factor"])))
        self.bars, self.days = {}, {}
        for path in (folder / "prices").glob("*.csv"):
            bars = {r["date"]: (float(r["open"]), float(r["close"]), float(r["dividend"] or 0), float(r["volume"] or 0))
                    for r in csv.DictReader(open(path, newline=""))}
            self.bars[path.stem], self.days[path.stem] = bars, sorted(bars)
        self.calendar = self.days["SPY"]

    def close(self, symbol, day):
        """Close on `day`, or the last one before it."""
        return self.bars[symbol][self.days[symbol][bisect_right(self.days[symbol], day) - 1]][1]

    def ended(self, symbol, day):
        return self.days[symbol][-1] < day

    def dollars_traded(self, symbol, day):
        """Average close x volume over the 63 sessions before `day`."""
        i = bisect_left(self.days[symbol], day)
        seen = [self.bars[symbol][d] for d in self.days[symbol][max(0, i - WINDOW):i]]
        return sum(close * volume for _, close, _, volume in seen) / len(seen) if seen else None

    def market_value(self, symbol, day):
        """Newest share count public before `day` x the close before `day`."""
        counts = [c for c in self.shares[symbol] if c[0] < day]
        i = bisect_left(self.days[symbol], day)
        if not counts or not i:
            return None
        prior, (_, as_of, shares) = self.days[symbol][i - 1], max(counts)
        price = self.bars[symbol][prior][1]
        for when, price_factor, share_factor in self.splits[symbol]:
            if as_of < when < day:
                shares *= share_factor   # the count is from before the split
            if when > prior:
                price *= price_factor    # undo later splits: the price as it was quoted then
        return shares * price


def capped(sizes, caps, total=1.0):
    """Share `total` in proportion to size. What is over a limit goes to the rest in proportion."""
    if sum(caps[s] for s in sizes) <= total:          # too few names for these limits: equal shares
        return {s: total / len(sizes) for s in sizes}
    fixed = {}
    while True:
        free = {s: v for s, v in sizes.items() if s not in fixed}
        room, whole = total - sum(fixed.values()), sum(free.values())
        over = [s for s, v in free.items() if room * v / whole > caps[s] + 1e-12]
        if not over:
            return {**fixed, **{s: room * v / whole for s, v in free.items()}}
        fixed.update({s: caps[s] for s in over})


def floored(weights, floor):
    """Lift small weights to the floor; the others shrink in proportion."""
    low = set()
    while True:
        new = {s for s, w in weights.items() if w < floor - 1e-12} - low
        if not new:
            return weights
        low |= new
        rest = sum(w for s, w in weights.items() if s not in low)
        weights = {s: floor if s in low else w * (1 - floor * len(low)) / rest for s, w in weights.items()}


def target_weights(data, day, skip=()):
    _, how, high, rest, floor = next(r for r in RULES if day >= r[0])
    size = data.dollars_traded if how == "volume" else data.market_value
    names = [s for s in data.members[max(d for d in data.members if d < day)] if s not in skip and not data.ended(s, day)]
    sizes = {s: size(s, day) for s in sorted(names)}
    for s in [s for s, v in sizes.items() if not v]:
        print("  no size:", day, s)
        del sizes[s]
    if day >= GROUPS_FROM:
        core = sorted((s for s in sizes if data.groups.get(s, "core") == "core"), key=lambda s: -sizes[s])
        caps = {s: COMPLEMENTARY_CAP if s not in core else high if s in core[:TOP] else rest for s in sizes}
        return floored(capped(sizes, caps), floor)
    top = sorted(sizes, key=lambda s: -sizes[s])[:TOP]
    first = capped(sizes, dict.fromkeys(sizes, high))      # stage 1: nobody above the top limit
    keep = {s: first[s] for s in top}                      # stage 2: the five biggest keep that weight
    others = {s: v for s, v in sizes.items() if s not in keep}
    return floored({**keep, **capped(others, dict.fromkeys(others, rest), 1 - sum(keep.values()))}, floor)


def rebalance_days(data, start, end):
    """First session of March, June, September and December."""
    first = {}
    for d in data.calendar:
        if d[5:7] in MONTHS:
            first.setdefault(d[:7], d)
    return [d for d in first.values() if start <= d <= end]


def simulate(data, start=START, end=None, cost=COST, skip=()):
    """Returns daily value [(day, dollars)], trades, target weights by day, and what is held at the end."""
    end = end or data.calendar[-1]
    due = set(rebalance_days(data, start, end))
    cash, units = CASH, {}
    daily, trades, targets = [], [], {}
    for day in (d for d in data.calendar if start <= d <= end):
        for s in [s for s in units if data.ended(s, day)]:           # bought out
            last = data.days[s][-1]
            amount = units.pop(s)
            cash += amount * data.close(s, last) * (1 - cost)
            trades.append((day, s, "END", amount, data.close(s, last)))
        for s, n in units.items():                                   # held overnight: gets the dividend
            if day in data.bars[s]:
                cash += n * data.bars[s][day][2]
        if day in due:
            weights = targets[day] = target_weights(data, day, skip)
            price = {s: data.bars[s][day][0] for s in {*weights, *units}}
            value = cash + sum(n * price[s] for s, n in units.items())
            fee = 0.0
            for _ in range(50):                                      # leave exactly enough for the fee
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
    units, daily = CASH / data.bars[symbol][days[0]][0], []
    for day in days:
        _, close, dividend, _ = data.bars[symbol][day]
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


def wins(data, end):
    """How many quarterly starts with at least a year to run end ahead of SPY."""
    starts = [d for d in rebalance_days(data, START, end) if (date.fromisoformat(end) - date.fromisoformat(d)).days >= 365]
    return sum(simulate(data, d, end)[0][-1][1] > hold(data, "SPY", d, end)[-1][1] for d in starts), len(starts)


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    data = Data(root / "data")
    daily, _, _, held = simulate(data)
    runs = {"Cyber portfolio": daily, "SPY": hold(data, "SPY"), "CIBR": hold(data, "CIBR"), "QQQ": hold(data, "QQQ")}
    print(f"$10,000 from {daily[0][0]} to {daily[-1][0]}")
    for name, series in runs.items():
        s = stats(series)
        print(f"  {name:16} ${s['end']:>9,.0f}  {s['per year']:5.1f}% a year  worst drop {s['worst drop']:6.1f}%"
              f"  Sharpe {s['sharpe']:.2f}")
    print("By year:", "  ".join(f"{y} {r:+.1f}%" for y, r in by_year(daily).items()))
    print("Ahead of SPY from %d of %d quarterly starts (all share one end date)" % wins(data, daily[-1][0]))
    print("The same test stopped at the end of 2025: %d of %d" % wins(data, "2025-12-31"))
    print("Held now:", ", ".join(f"{s} {100 * w:.1f}%" for s, w in sorted(held.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
