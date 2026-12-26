# 42 cybersecurity stocks, one set of rules

A cybersecurity portfolio built with the published method behind the CIBR ETF's index (the Nasdaq CTA Cybersecurity Index), with my own weights.

**Result:** $10,000 in December 2019 became $40,994, against $25,651 for SPY. CIBR itself ended close behind, at $39,901.

*Hypothetical backtest. Not financial advice. Not connected to CIBR, its managers or its index provider.*

| $10,000, Dec 2, 2019 to Dec 18, 2026 | End value | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|
| **Cyber portfolio** | **$40,994** | **22.2%** | **-33%** | **0.86** |
| SPY | $25,651 | 14.3% | -34% | 0.77 |
| CIBR | $39,901 | 21.7% | -34% | 0.86 |
| QQQ | $34,487 | 19.2% | -35% | 0.83 |

*Made with a kit I'm building. [What kit?](../README.md#how-are-these-made)*

<a href="images/03.png"><img src="images/03.png" alt="Top 10 holdings on December 18, 2026" width="320"></a>

All the cards are in [images](images). The script prints all 42 holdings.

## The rules
1. **Who qualifies:** companies the index counts as cybersecurity. The names come from the newest public SEC holdings filing of CIBR, the fund that follows the index. No weight is copied.
2. **Listings:** US only.
3. **Size:** average dollars traded a day until September 18, 2022, then market value, using the share count that was public at the time.
4. **Limits:** bigger companies get more, up to a limit. Each reset uses the index rules in force on that day:

| From | Five biggest | The rest | Smallest |
|---|---|---|---|
| start | 6% | 3% | none |
| Sep 19, 2022 | 6% | 3% | 0.25% |
| Jun 24, 2024 | 8% | 4% | 0.25% |
| Dec 22, 2025 | 8% | 4% | 0.10% |
| Mar 23, 2026 | 8%, core companies only | 4% core, 2% complementary | 0.10% |

5. **Reset:** at the open on the first trading day of March, June, September and December. If there are too few names for the lower limit to add up, they share equally.
6. **Costs:** 0.02% on every buy and every sell. Dividends and buyout cash wait for the next reset.

## Run it yourself
Needs Python 3.10 or newer. Prices are downloaded, not included here.

```
pip install yfinance==1.8.0
python3 fetch_prices.py
python3 backtest.py
```

The download takes about six minutes, because one free source is slow.
Free price sources sometimes change old prices, so small differences are normal.

## Good to know
- **It isn't the index.** The index counts only freely traded shares, holds foreign listings such as Trend Micro and Thales, and resets about three weeks later.
- **The core and complementary groups are my own call.** The index provider doesn't publish its list.
- **Most of the lead came in 2026.** Stop at the end of 2025 and it was ahead of SPY from only 5 of 21 quarterly starts.
- The rules were written with hindsight.
- No taxes.
