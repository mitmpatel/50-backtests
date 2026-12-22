"""Download the daily prices and exchange rates the backtest needs.

Live stocks come from Yahoo. Stocks that were bought out or delisted come from Sina Finance,
because Yahoo drops them. Both are free and unofficial, so they can change or stop working.
Run: pip install yfinance==1.8.0 && python3 fetch_prices.py"""
import csv, json, re, time, urllib.request
from pathlib import Path
import yfinance as yf

DATA = Path(__file__).resolve().parent / "data"
PRICES = DATA / "prices"
START, LAST = "2020-04-01", "2026-12-18"
LIVE = "T BA BALL CMCSA ECHO GSAT HON LHX LMT NOC RTX SIRI TRMB VSAT SPCE GRMN GILT ASTS MDA.TO BKSY MNTS RDW RKLB SPIR TSAT ARQQ PL SIDU SATL CMTL LUNR KRMN SOLS VOYG FLY GOGO KVHI FEIM SPCX FJET STM YSS HAWK HONA UFO SPY QQQ".split()
# First real session of today's company under this ticker. Earlier bars belong to another company or a shell.
CUT = {"ASTS": "2021-04-07", "BKSY": "2021-09-10", "MNTS": "2021-08-13", "RDW": "2021-09-03", "RKLB": "2021-08-25", "SPIR": "2021-08-17",
       "ARQQ": "2021-09-07", "PL": "2021-12-08", "SATL": "2022-01-26", "LUNR": "2023-02-14",   # blank-cheque shells before the merger
       "TSAT": "2021-11-19",                                                                     # Loral (LORL) before the merger, on Yahoo
       "SOLS": "2025-10-30", "HONA": "2026-06-29"}                                               # thin when-issued trading before the spin-off
# Two days where Yahoo's bar stops partway through the session
FIX = {("SPCX", "2026-06-16"): dict(high=225.64, low=195.13, close=201.80, volume=322149164), ("GRMN", "2021-12-07"): dict(close=136.44, volume=1413610)}
COLUMNS = ["date", "open", "high", "low", "close", "volume", "dividend", "split"]

DIVIDENDS = {("QQQ", "2020-09-21"): 0.388}      # missing at Yahoo
# Cash dividends of the delisted names: {ex-date: dollars}
GONE_DIVIDENDS = json.loads((DATA / "delisted_dividends.json").read_text())
GONE_SPLITS = {"ASTR": {"2023-09-14": 1 / 15}}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(request, timeout=60).read().decode("utf-8", "replace")


def save(symbol, rows):
    with open(PRICES / f"{symbol}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLUMNS); w.writerows(rows)
    print(symbol, len(rows), rows[0][0], rows[-1][0])


def live(symbol):
    for attempt in range(4):
        try:
            h = yf.Ticker(symbol).history(start=START, end="2026-12-19", auto_adjust=False, actions=True)
            if len(h):
                break
        except Exception as error:
            print("retry", symbol, error)
        time.sleep(8 * (attempt + 1))
    rows = []
    for stamp, r in h.iterrows():
        day = str(stamp)[:10]
        if day < CUT.get(symbol, START):
            continue
        bar = dict(open=r["Open"], high=r["High"], low=r["Low"], close=r["Close"], volume=r["Volume"])
        bar.update(FIX.get((symbol, day), {}))
        rows.append([day] + [round(float(bar[k]), 6) for k in ("open", "high", "low", "close")]
                    + [int(bar["volume"]), DIVIDENDS.get((symbol, day), round(float(r["Dividends"]), 6)), float(r["Stock Splits"])])
    save(symbol, rows)


def gone(symbol, last):
    text = get(f"https://stock.finance.sina.com.cn/usstock/api/jsonp_v2.php/var%20x=/US_MinKService.getDailyK?symbol={symbol.lower()}")
    bars = [b for b in json.loads(re.search(r"\((\[.*\])\)", text, re.S)[1]) if START <= b["d"] <= last]
    splits, dividends, later, rows = GONE_SPLITS.get(symbol, {}), GONE_DIVIDENDS.get(symbol, {}), 1.0, []
    for b in reversed(bars):                      # Sina prices are as traded: adjust them for later splits
        rows.append([b["d"]] + [round(float(b[k]) / later, 6) for k in "ohlc"]
                    + [round(float(b["v"]) * later), round(dividends.get(b["d"], 0) / later, 6), splits.get(b["d"], 0)])
        later *= splits.get(b["d"], 1)
    save(symbol, rows[::-1])


def exchange_rate():
    data = json.loads(get(f"https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?start_date={START}&end_date={LAST}"))
    (DATA / "fx").mkdir(exist_ok=True)
    with open(DATA / "fx/CAD.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "usd_per_unit"])
        w.writerows((o["d"], round(1 / float(o["FXUSDCAD"]["v"]), 8)) for o in data["observations"])


if __name__ == "__main__":
    PRICES.mkdir(parents=True, exist_ok=True)
    for s in LIVE:
        live(s); time.sleep(0.3)
    for r in csv.DictReader(open(DATA / "delisted.csv")):
        gone(r["symbol"], r["last_session"]); time.sleep(0.4)
    exchange_rate()
