# Own Micron only while you sleep

Buy Micron (MU) at every close and sell at the next open, every night since 2007.

**Result:** $10,000 became $1.99M, against $589K for just holding. But it beat holding from only 2 of 18 January starting years, so the win depends on when you start.

*Hypothetical backtest. Not financial advice.*

| $10,000, Jan 3, 2007 to Dec 18, 2026 | End value | Per year | Worst drop |
|---|---:|---:|---:|
| **Overnight, 0.02% each way** | **$1,987,719** | **30.4%** | **-61%** |
| Overnight, no costs | $14,817,109 | 44.2% | -54% |
| Overnight, 0.05% each way | $97,666 | 12.1% | -72% |
| Just holding MU | $589,478 | 22.7% | -88% |
| Daytime only, no costs | $398 | -14.9% | -98% |
| Just holding SPY | $74,020 | 10.6% | -55% |

*Made with a kit I'm building. [What kit?](../README.md#how-are-these-made)*

<a href="images/01.png"><img src="images/01.png" alt="The strategy" width="320"></a>

All the cards are in [images](images).

## The rules
1. **Buy** at the official close with all the cash.
2. **Sell** everything at the next official open. Repeat every session.
3. **Start** with $10,000. Fractional shares, no borrowing. Cash earns nothing during the day.
4. **Costs:** 0.02% on every buy and every sell.
5. **Dividends:** holding at the close before the ex-dividend date earns the dividend.
6. **Comparison:** buy and hold pays the cost once and reinvests dividends.

## Run it yourself
Needs Python 3.10 or newer. Prices are downloaded, not included here.

```
pip install yfinance==1.8.0
python3 fetch_prices.py
python3 backtest.py
```

Free price sources sometimes change old prices, so small differences are normal.

## Good to know
- **Costs decide it.** Trading twice a day, 0.05% each way instead of 0.02% cuts $1.99M to $98K.
- **Dates decide it too.** The script prints every January start from 2008 to 2025.
- Closing orders go in a few minutes before the close, so a real fill can differ from the test.
- No taxes, and no allowance for large orders moving the price.
