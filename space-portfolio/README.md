# 39 space stocks, one set of rules

A space portfolio built with the published method behind the UFO ETF's index (the VettaFi Space Index, formerly the S-Network Space Index), with my own weights.

**Result:** $10,000 in August 2020 became $31,976, against $24,202 for SPY. One stock made the difference: without AST SpaceMobile it ends at $22,243.

*Hypothetical backtest. Not financial advice. Not connected to UFO, its managers or its index provider.*

| $10,000, Aug 3, 2020 to Dec 18, 2026 | End value | Per year | Worst drop | Sharpe |
|---|---:|---:|---:|---:|
| **Space portfolio** | **$31,976** | **20.0%** | **-57%** | **0.69** |
| SPY | $24,202 | 14.9% | -24% | 0.90 |
| QQQ | $26,236 | 16.3% | -35% | 0.77 |
| UFO | $21,743 | 13.0% | -50% | 0.55 |

*Made with a kit I'm building. [What kit?](../README.md#how-are-these-made)*

<a href="images/03.png"><img src="images/03.png" alt="Top 10 holdings on December 18, 2026" width="320"></a>

All the cards are in [images](images). The script prints all 39 holdings.

## The rules
1. **Who qualifies:** space is at least 20% of sales, or more than $500 million a year. The names come from the newest public SEC holdings filing of UFO, the fund that follows the index. No weight is copied.
2. **Listings:** US and Canada only.
3. **Two groups:** companies that make at least half their money from space share 80%. The rest share 20%.
4. **Size:** inside each group, weight follows market value, using the share count that was public at the time.
5. **Limits:** 4.8% for a mostly-space company and 2.4% for a partly-space one. From May 15, 2026, a mostly-space company worth $100 billion or more can go to 15%. If a group has too few names for its limit, every name can take an equal share instead.
6. **Reset:** at the open on the first trading day of February, May, August and November.
7. **Costs:** 0.02% on every buy and every sell. Dividends and buyout cash wait for the next reset.

## Run it yourself
Needs Python 3.10 or newer. Prices are downloaded, not included here.

```
pip install yfinance==1.8.0
python3 fetch_prices.py
python3 backtest.py
```

Free price sources sometimes change old prices, so small differences are normal.

## Good to know
- **It isn't the index.** The index counts only freely traded shares and holds foreign listings such as SES and Airbus. This uses full market value and leaves those out.
- **The groups are my own call**, based on company filings.
- **The end date matters.** It trailed SPY at the end of 2021, 2022, 2023 and 2024.
- The rules were written with hindsight.
- No taxes, and no allowance for moving the price of tiny stocks.
