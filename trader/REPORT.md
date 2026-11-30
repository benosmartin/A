# ASX Paper Trader

_Real ASX prices, make-believe money. Last run: Tue 01 Dec 2026 10:13 Sydney (market OPEN)._

| Equity | P/L | Cash | Realised P/L | Trades |
|---|---|---|---|---|
| **A$997.51** | -2.49 (-0.25%) | A$16.27 | +0.00 | 6 |

## Holdings

| Code | Shares | Entry price | Now (bid) | Value | Return (after fees) |
|---|---|---|---|---|---|
| CPU | 3 | 47.530 | 48.090 | 144.27 | -0.91% |
| IAG | 20 | 9.220 | 9.270 | 185.40 | -1.07% |
| NST | 7 | 24.740 | 24.550 | 171.85 | -2.46% |
| SUN | 9 | 20.800 | 21.080 | 189.72 | -0.25% |
| WTC* | 5 | 55.672 | 58.000 | 290.00 | +1.98% |

## Rules

Balanced: up to 5 positions at ~19% each, max 2 per sector, whole shares, buy at ask / sell at bid, A$3 brokerage per trade. Stop-loss -5%; trailing stop -4% from peak once up 4%. Aggressive slot: idle cash over A$80 goes into the top-scored name with a -3% stop and -3% trailing stop once up 3% (marked * in holdings). Swaps need a score edge of 5 and 7 runs held. Endgame from Fri 04 Dec 12:00: trailing stop -2% once up 2%, no swaps, buys only at score 6+. Trades only while the ASX is open (10:00-16:00 Sydney, Mon-Fri).

Full logs: `state/trades.csv`, `state/equity.csv`.
