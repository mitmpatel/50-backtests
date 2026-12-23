# Buy the dip, but only the sharp ones

When the S&P 500 (SPY) falls hard in an uptrend, buy at the close. Sell on the first bounce. This is a version of the two-day RSI rule from Larry Connors and Cesar Alvarez's 2008 book, *Short Term Trading Strategies That Work*.

**Result:** it won 76% of 264 trades and turned $10,000 into $48,130. Just holding SPY made $282,434. The strategy was in the market only 11% of the time.

*Hypothetical backtest. Not financial advice. Not connected to the book's authors.*

| $10,000, Nov 11, 1993 to Dec 18, 2026 | End value | Per year | Worst drop |
|---|---:|---:|---:|
| **Dip buying, 0.02% each way** | **$48,130** | **4.9%** | **-15%** |
| Dip buying, no costs | $53,490 | 5.2% | -15% |
| Dip buying, 0.10% each way | $31,549 | 3.5% | -15% |
| Dip buying, trading at the next open | $39,003 | 4.2% | -15% |
| Dip buying, RSI below 5 | $25,480 | 2.9% | -14% |
| Just holding SPY | $282,434 | 10.6% | -55% |

*Made with a kit I'm building. [What kit?](../README.md#how-are-these-made)*

<a href="images/01.png"><img src="images/01.png" alt="The strategy" width="320"></a>

All the cards are in [images](images).

## The rules
1. **Buy** at the close when SPY is above its 200-day average and its 2-day RSI (Wilder) is below 10.
2. **Sell** at the first later close above the 5-day average. No stop loss.
3. **Averages** include that day's close. Prices are adjusted for splits, not dividends.
4. **Start** with $10,000, all in on each trade. Fractional shares, no borrowing. Idle cash earns nothing.
5. **Costs:** 0.02% on every buy and every sell.
6. **Dividends:** holding at the close before the ex-dividend date earns the dividend. Buy and hold reinvests it.

## Run it yourself
Needs Python 3.10 or newer. Prices are downloaded, not included here.

```
pip install yfinance==1.8.0
python3 fetch_prices.py
python3 backtest.py
```

Free price sources sometimes change old prices, so small differences are normal.

## Good to know
- **You can't follow it exactly.** The rule needs the closing price, and closing orders are due just before it is known. Trading at the next open ends at $39,003.
- **0.02% is too kind to the 1990s**, when an online trade cost about $15.
- No taxes.
