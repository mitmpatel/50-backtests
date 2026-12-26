"""Download the daily prices the backtest needs.

Live stocks come from Yahoo. Companies that were bought out come from Sina Finance, because Yahoo drops
them, and two that Sina lacks come from DoltHub's open stock database (about two minutes of waiting).
All are free and unofficial, so they can change or stop working.
Run: pip install yfinance==1.8.0 && python3 fetch_prices.py"""
import csv, json, re, time, urllib.parse, urllib.request
from pathlib import Path
import yfinance as yf

DATA = Path(__file__).resolve().parent / "data"
PRICES = DATA / "prices"
START, LAST = "2019-06-01", "2026-12-18"
LIVE = ("ACN AKAM ANET ARQQ ATEN AVGO BAH BB CHKP CRWD CSCO CVLT DDOG DT ESTC FFIV FROG FSLY FTNT GEN GOOGL IBM INFY ITRI LDOS MSFT NET NTAP NTCT "
        "NTSK OKTA OSPN OTEX PANW QLYS RBBN RBRK RDWR RPD S SAIC TENB TLS VRNS VRSN ZD ZS SPY CIBR QQQ").split()
CUT = {"ARQQ": "2021-09-07"}              # before this date the ticker was a blank-cheque shell
# Dividends Yahoo lacks or repeats, from company and fund reports
DIVIDENDS = {("ACN", "2025-10-10"): 1.63, ("ACN", "2026-01-13"): 1.63, ("INFY", "2026-11-03"): 0.27481,
             ("QQQ", "2020-09-21"): 0.388, ("OTEX", "2019-11-29"): 0.0}
DROP = {("GEN", "2019-11-05")}            # a filler bar with no trading
DOLT = ("MANT", "SAIL")                   # not at Sina. SAIL is the first SailPoint, bought out in 2022
COLUMNS = ["date", "open", "high", "low", "close", "volume", "dividend", "split"]


def rows(name):
    with open(DATA / name, newline="") as f:
        return list(csv.DictReader(f))


GONE_DIVIDENDS = json.loads((DATA / "delisted_dividends.json").read_text())
VOLUME = {(r["symbol"], r["date"]): int(r["volume"]) for r in rows("volume_fixes.csv")}    # days the source missed part of the trading


def get(url):
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(request, timeout=120).read().decode("utf-8", "replace")
        except OSError as error:
            print("  retry", error)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("gave up on " + url[:80])


def save(symbol, bars):
    with open(PRICES / f"{symbol}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(COLUMNS); w.writerows(bars)
    print(symbol, len(bars), bars[0][0], bars[-1][0], flush=True)


def live(symbol):
    for attempt in range(4):
        try:
            h = yf.Ticker(symbol).history(start=START, end="2026-12-19", auto_adjust=False, actions=True)
            if len(h):
                break
        except Exception as error:
            print("retry", symbol, error)
        time.sleep(8 * (attempt + 1))
    out = []
    for stamp, r in h.iterrows():
        day = str(stamp)[:10]
        if day < CUT.get(symbol, START) or (symbol, day) in DROP:
            continue
        out.append([day] + [round(float(r[k]), 6) for k in ("Open", "High", "Low", "Close")]
                   + [VOLUME.get((symbol, day), int(r["Volume"])), DIVIDENDS.get((symbol, day), round(float(r["Dividends"]), 6)),
                      float(r["Stock Splits"])])
    save(symbol, out)


def sina(ticker):
    text = get(f"https://stock.finance.sina.com.cn/usstock/api/jsonp_v2.php/var%20x=/US_MinKService.getDailyK?symbol={ticker.lower()}")
    return [dict(date=b["d"], open=b["o"], high=b["h"], low=b["l"], close=b["c"], volume=b["v"])
            for b in json.loads(re.search(r"\((\[.*\])\)", text, re.S)[1])]


def dolthub(days):
    """Daily bars of the DOLT names. The table is sorted by date, so it is asked for in slices of days."""
    found = [r for r in rows("missing_bars.csv")]          # five days DoltHub lacks
    for i in range(0, len(days), 150):
        query = (f"SELECT act_symbol, date, open, high, low, close, volume FROM ohlcv WHERE date IN ({','.join(map(repr, days[i:i + 150]))}) "
                 f"AND act_symbol IN ({','.join(map(repr, DOLT))})")
        for attempt in range(5):
            reply = json.loads(get("https://www.dolthub.com/api/v1alpha1/post-no-preference/stocks/master?q=" + urllib.parse.quote(query)))
            if reply["query_execution_status"] == "Success":
                break
            time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit("DoltHub did not answer; try again later")
        found += [dict(r, symbol=r["act_symbol"]) for r in reply["rows"]]
        print("DoltHub", min(i + 150, len(days)), "of", len(days), "days", flush=True)
    return found


def gone(symbol, last, bars):
    out = []
    for b in sorted(bars, key=lambda b: b["date"]):
        if START <= b["date"] <= last:
            out.append([b["date"]] + [round(float(b[k]), 6) for k in ("open", "high", "low", "close")]
                       + [VOLUME.get((symbol, b["date"]), int(float(b["volume"] or 0))), GONE_DIVIDENDS.get(symbol, {}).get(b["date"], 0), 0])
    save(symbol, out)


if __name__ == "__main__":
    PRICES.mkdir(parents=True, exist_ok=True)
    for s in LIVE:
        live(s); time.sleep(0.3)
    last = {r["symbol"]: r["last_session"] for r in rows("delisted.csv")}
    for s in last:
        if s in DOLT:
            continue
        bars = sina(s)
        if s == "MNDT":                                     # called FireEye (FEYE) until 2021-10-04
            bars = [b for b in sina("FEYE") if b["date"] <= "2021-10-04"] + [b for b in bars if b["date"] > "2021-10-04"]
        gone(s, last[s], bars); time.sleep(0.4)
    with open(PRICES / "SPY.csv", newline="") as f:
        days = [r["date"] for r in csv.DictReader(f) if r["date"] <= max(last[s] for s in DOLT)]
    bars = dolthub(days)
    for s in DOLT:
        gone(s, last[s], [b for b in bars if b["symbol"] == s])
