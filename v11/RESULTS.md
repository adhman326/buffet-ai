# V11 first experiments

**Decision on December 25, 2026**  
Keep the $1,000 paper account in cash for comparison. Reject all 26 tested variants for promotion. The $50 weekly average and 70% profitable-week target remain open. No orders were placed and V10 is unchanged.

[Objective and rules recorded before scoring](OBJECTIVE.md) · [Simulation and verification code](README.md)

## What failed

Over 260 complete UTC weeks from December 6, 2021 through November 29, 2026, all 26 variants lost money after costs. None reached 50 in its quote currency in any week. Median weekly profit was zero for every variant, both overall and in each time split. The highest count of profitable weeks was 42 of 260, versus 182 required. Cash earning zero beat all 26 over the full period.

The smallest loss in USD came from weekly leadership with limit buys. The account ended at **$983.96**, down $16.04. It had 11 winning, 35 losing and 214 flat weeks. Its best week made $8.94 and its worst lost $4.17. Only one of the final 52 weeks was profitable. Its 95% block resampling interval for mean weekly net ran from −$0.19 to +$0.09.

### Why execution mattered

| Coinbase leadership | Fills / candidates | Gross | Fees | Slippage | Net | Net per fill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| market | 178 / 180 | $31.23 | $44.81 | $6.30 | −$19.88 | −$0.11 |
| limit | 72 / 180 | $3.34 | $17.92 | $1.46 | −$16.04 | −$0.22 |

Both groups used the same signal. Limit buys filled less often and lost more per fill. The smaller total loss gives little reason to prefer them. The market buys produced a positive gross result that fees alone more than consumed. Slippage includes the stop penalty. Components are rounded independently.

## Can better coin selection alone reach 50?

For each fixed schedule, give a hypothetical trader advance knowledge of winners, the better entry type for each coin, and the full starting risk budget at each decision. Let it skip every loser, ignore correlated exposure reductions and loss pauses, and pick at most three coins. The first estimate retains the scheduled exits and stops. The second also ignores stops and grants the best high, even if it came before the fill within the same candle. Both include modeled costs.

| Venue and set | Decision interval | Mean per week with fixed exits | Mean per week with best exits | Weeks ≥ 50 with best exits |
| --- | ---: | ---: | ---: | ---: |
| Coinbase 3 · USD | Weekly | 2.22 | 4.65 | 1 |
| Coinbase 3 · USD | Daily | 3.85 | 7.82 | 0 |
| Coinbase 3 · USD | 6 hours | 3.90 | 8.52 | 0 |
| Binance 3 · USDT | Weekly | 2.26 | 4.64 | 1 |
| Binance 3 · USDT | Daily | 3.85 | 7.80 | 0 |
| Binance 3 · USDT | 6 hours | 3.88 | 8.48 | 0 |
| Binance 15 · USDT | Weekly | 5.55 | 11.11 | 6 |
| Binance 15 · USDT | Daily | 11.17 | 20.41 | 8 |
| Binance 15 · USDT | 6 hours | 13.18 | 26.48 | 18 |

**The highest USD average was $8.52 a week even with advance knowledge of both picks and exits.** These deliberately optimistic calculations apply only to the tested entry schedules, two entry methods, eligibility rules, position sizing and one attempt per coin per window. They cannot be traded and do not bound other designs. USDT results are separate observations and do not count toward the USD target.

## Results for every variant

Each simulation starts with 1,000 units of its own quote currency and carries the balance forward. Wins, losses and flat weeks include all 260 weeks. The 5% drawdown rule stopped new entries for 19 variants, including five on Coinbase. It is checked at the next decision window, so losses can exceed 5%. Halted weeks stay in the denominator. A flat result after a halt says nothing about recovery.

Leadership buys established winners weekly. Equal budgets is the weekly control. Reversal buys laggards starting to recover daily. Close location and buying pressure use six-hour price and volume signals. Buying pressure uses the exchange’s buyer-initiated volume. Each signal is paired with market and limit orders.

### Coinbase · BTC, ETH and SOL · USD

| Rule and order | Fills | Total net | Mean/week | Win / loss / flat | Best week | Drawdown | Halt date UTC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | 178 | −19.88 | −0.076 | 31 / 57 / 172 | 8.41 | 3.62% | — |
| Leadership limit | 72 | −16.04 | −0.062 | 11 / 35 / 214 | 8.94 | 3.30% | — |
| Equal budgets market | 119 | −48.38 | −0.186 | 12 / 34 / 214 | 5.38 | 5.01% | 2022-10-24 |
| Equal budgets limit | 268 | −51.00 | −0.196 | 41 / 94 / 125 | 11.68 | 5.10% | 2026-09-14 |
| Reversal market | 141 | −49.75 | −0.191 | 14 / 63 / 183 | 2.42 | 5.04% | 2023-09-12 |
| Reversal limit | 161 | −48.61 | −0.187 | 33 / 90 / 137 | 2.61 | 4.89% | — |
| Close location market | 265 | −49.80 | −0.192 | 1 / 16 / 243 | 0.03 | 5.08% | 2022-03-31 |
| Close location limit | 219 | −49.25 | −0.189 | 1 / 32 / 227 | 0.24 | 5.04% | 2022-07-19 |

| Rule and order | First 208 mean | Last 52 mean | Last 52 wins | Profit factor | Net ex top 5 | Net at 2× slip | Net at 0.90% fee |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | −0.034 | −0.248 | 6 | 0.842 | −46.43 | −25.15 | −37.30 |
| Leadership limit | −0.043 | −0.137 | 1 | 0.698 | −39.48 | −17.18 | −22.88 |
| Equal budgets market | −0.233 | 0.000 | 0 | 0.380 | −59.45 | −50.02 | −48.12 |
| Equal budgets limit | −0.175 | −0.280 | 6 | 0.687 | −78.28 | −49.55 | −52.23 |
| Reversal market | −0.239 | 0.000 | 0 | 0.276 | −57.97 | −49.05 | −49.87 |
| Reversal limit | −0.202 | −0.127 | 5 | 0.378 | −59.17 | −50.70 | −50.69 |
| Close location market | −0.239 | 0.000 | 0 | 0.215 | −53.62 | −50.60 | −49.95 |
| Close location limit | −0.237 | 0.000 | 0 | 0.120 | −52.55 | −49.07 | −49.03 |

### Binance · BTC, ETH and SOL · USDT

| Rule and order | Fills | Total net | Mean/week | Win / loss / flat | Best week | Drawdown | Halt date UTC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | 178 | −15.47 | −0.059 | 31 / 57 / 172 | 8.45 | 3.30% | — |
| Leadership limit | 76 | −12.69 | −0.049 | 13 / 33 / 214 | 8.97 | 2.82% | — |
| Equal budgets market | 119 | −48.45 | −0.186 | 12 / 34 / 214 | 5.38 | 5.02% | 2022-10-24 |
| Equal budgets limit | 282 | −52.11 | −0.200 | 42 / 100 / 118 | 11.77 | 5.26% | 2026-11-30 |
| Reversal market | 168 | −49.13 | −0.189 | 20 / 69 / 171 | 2.43 | 5.10% | 2023-12-14 |
| Reversal limit | 161 | −48.15 | −0.185 | 36 / 90 / 134 | 2.59 | 4.86% | — |
| Close location market | 288 | −49.46 | −0.190 | 1 / 18 / 241 | 0.04 | 5.03% | 2022-04-11 |
| Close location limit | 213 | −49.44 | −0.190 | 2 / 29 / 229 | 0.23 | 5.03% | 2022-07-14 |
| Buying pressure market | 265 | −49.64 | −0.191 | 0 / 21 / 239 | 0.00 | 5.02% | 2022-04-27 |
| Buying pressure limit | 225 | −51.31 | −0.197 | 0 / 38 / 222 | 0.00 | 5.13% | 2022-09-06 |

| Rule and order | First 208 mean | Last 52 mean | Last 52 wins | Profit factor | Net ex top 5 | Net at 2× slip | Net at 0.90% fee |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | −0.012 | −0.249 | 6 | 0.873 | −42.05 | −20.92 | −33.51 |
| Leadership limit | −0.033 | −0.113 | 2 | 0.769 | −37.00 | −13.99 | −20.18 |
| Equal budgets market | −0.233 | 0.000 | 0 | 0.380 | −59.52 | −50.09 | −48.18 |
| Equal budgets limit | −0.172 | −0.315 | 8 | 0.696 | −79.50 | −45.62 | −51.98 |
| Reversal market | −0.236 | 0.000 | 0 | 0.350 | −58.38 | −49.89 | −50.48 |
| Reversal limit | −0.205 | −0.107 | 6 | 0.387 | −58.67 | −50.35 | −46.97 |
| Close location market | −0.238 | 0.000 | 0 | 0.272 | −55.03 | −49.42 | −49.56 |
| Close location limit | −0.238 | 0.000 | 0 | 0.109 | −52.36 | −49.60 | −49.53 |
| Buying pressure market | −0.239 | 0.000 | 0 | 0.245 | −55.33 | −50.87 | −49.53 |
| Buying pressure limit | −0.247 | 0.000 | 0 | 0.091 | −53.80 | −49.81 | −50.28 |

### Binance · 15 assets · USDT

| Rule and order | Fills | Total net | Mean/week | Win / loss / flat | Best week | Drawdown | Halt date UTC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | 278 | −48.07 | −0.185 | 36 / 88 / 136 | 17.22 | 5.19% | 2026-07-13 |
| Leadership limit | 123 | −16.64 | −0.064 | 29 / 50 / 181 | 8.63 | 2.12% | — |
| Reversal market | 190 | −50.09 | −0.193 | 3 / 20 / 237 | 1.23 | 5.07% | 2022-05-13 |
| Reversal limit | 216 | −49.37 | −0.190 | 12 / 46 / 202 | 4.44 | 5.01% | 2023-02-17 |
| Close location market | 242 | −48.73 | −0.187 | 0 / 6 / 254 | 0.00 | 5.02% | 2022-01-15 |
| Close location limit | 259 | −48.20 | −0.185 | 1 / 16 / 243 | 0.45 | 5.01% | 2022-03-29 |
| Buying pressure market | 214 | −48.86 | −0.188 | 1 / 6 / 253 | 0.01 | 5.00% | 2022-01-17 |
| Buying pressure limit | 266 | −48.74 | −0.187 | 0 / 19 / 241 | 0.00 | 5.03% | 2022-04-15 |

| Rule and order | First 208 mean | Last 52 mean | Last 52 wins | Profit factor | Net ex top 5 | Net at 2× slip | Net at 0.90% fee |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Leadership market | −0.158 | −0.292 | 5 | 0.797 | −89.35 | −48.82 | −41.39 |
| Leadership limit | −0.081 | 0.002 | 6 | 0.832 | −46.06 | −19.39 | −27.96 |
| Reversal market | −0.241 | 0.000 | 0 | 0.311 | −56.55 | −48.84 | −50.52 |
| Reversal limit | −0.237 | 0.000 | 0 | 0.338 | −55.67 | −50.19 | −48.65 |
| Close location market | −0.234 | 0.000 | 0 | 0.217 | −52.82 | −48.80 | −48.48 |
| Close location limit | −0.232 | 0.000 | 0 | 0.249 | −52.32 | −49.79 | −49.44 |
| Buying pressure market | −0.235 | 0.000 | 0 | 0.175 | −52.66 | −49.83 | −49.98 |
| Buying pressure limit | −0.234 | 0.000 | 0 | 0.241 | −52.71 | −49.26 | −49.01 |

## Validation and limitations

The first 208 weeks and final 52 are chronological diagnostics on historical data. No variant passed the first period. The only positive final-period average was about 0.002 USDT per week for leadership with limit orders on the 15-coin set. Even that variant lost 16.64 USDT overall. Every variant also lost money under each cost stress and after subtracting its five best trades. The maximum fill count was 288 against a minimum of 300. No lower endpoint from 5,000 four-week block resamples exceeded zero.

The three original USD series had 65, 66 and 68 missing 15-minute bars respectively. Each Binance series had five. Missing bars cancel pending buys and trigger exits at the next observed open. Historical data checks and truncated-history signal tests passed. The trade ledgers reconciled 5,186 fills to cash and weekly totals across all variants. These are repeated simulations over shared data, so the fills are not independent observations.

Assumptions include a 15-minute entry delay, a 0.60% fee per side, asset-specific slippage, and a $5 equivalent minimum. Limit orders must trade through by 0.10% within an hour. Queue position, exact lot rounding and real fills remain unverified. The fixed 15-asset universe may favor coins that survived. The initial wide replay exceeded memory. The completed run used disk-backed data and per-column calculations with unchanged trading rules.

## Next experiment to prioritize

Test whether price-triggered entries with flexible holding periods create enough opportunity on USD pairs. Start by measuring an optimistic opportunity bound under the same capital, costs and risk rules. Only develop signals if that bound clears $50 per week. Reserve new paper observations for independent confirmation. No candidate advances from this round.
