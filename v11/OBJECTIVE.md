# V11 objective

**Starting paper capital is $1,000 total. The initial target is $50 in average weekly net profit after fees and slippage.** This requires 5% per week on starting capital. Track how often individual weeks reach $50 separately from the average.

Keep flat weeks in the average and report the median, percentage of profitable weeks and drawdown. Carry forward the 70% positive-week benchmark for consistency, with no leverage. **First checkpoint, December 25, 2026.** The target remains open. All 26 variants lost money over 260 weeks after modeled costs. No variant reached 50 in its quote currency in any week. The smallest loss in USD was $16.04 over five years. Even perfect selection and exits under the tested Coinbase schedules averaged at most $8.52 a week. Prioritize price-triggered entries and flexible holding periods for the next feasibility test. [Full results](RESULTS.md) · [Reproduction code](README.md)

This is a separate research objective. The V10 forward test and its locked rules remain unchanged.

## Confirmed V11 objective · December 25, 2026

The research goal is **$50 average weekly net on $1,000** and at least **70% profitable weeks**. Report weeks that actually earn $50 as a separate count. The target remains fixed. This is a paper simulation only. Leave V10 and its forward observations untouched.

## First experiment · Frozen before scoring

Test signal quality and the limits imposed by execution. Use 260 complete UTC weeks starting December 6, 2021. Evaluate the first 208 and the final 52 separately. Require the mean target, positive median and 70% profitable weeks in each period and overall. Require maximum drawdown at most 5%, at least 300 trades, profit factor of 1.5, and positive net after removing the five largest winners, under doubled slippage and under 0.90% fees per side. Use 5,000 four-week block resamples. Require a positive lower 95% bound and corroboration on a separate venue. A historical pass needs subsequent paper validation.

Start each experiment with $1,000 total. Carry profits and losses across week and month boundaries without adding funds. Divide available capital into three equal trading budgets, capped at $333.33 recurring per position. Cap planned loss at 0.5% of each budget, including both fees, slippage and stop costs. Divide that risk by one plus the number of earlier choices with hourly return correlation of at least 0.65 over the preceding seven days. Treat uncertain correlations as high. Do not borrow or short. Pause entries after a 2% daily loss and halt further entries once a 5% portfolio drawdown is observed. Check these limits between decision windows and mark open positions to net liquidation value every 15 minutes.

Compare the original BTC, ETH and SOL set on Coinbase USD with the same three on Binance USDT. Separately expand Binance to 15 assets by adding ADA, LTC, DOGE, LINK, DOT, AVAX, BCH, XLM, UNI, ATOM, ETC and XRP. Keep venues separate. This is a fixed research sample with potential survivorship bias. Require at least 99% coverage in the previous 28 days, adequate recent dollar volume and valid signal inputs. Use a modeled $5 order floor. Verify the original candles and the public archive checksums.

## Entry decisions

At each scheduled decision, rank eligible assets and allow one entry in each of the top three qualifying coins. Use only completed information, then wait a full 15 minutes before submitting any order. Compare these four economic hypotheses with cash and a simple weekly equal-weight control on the three original coins.

1. **Weekly leadership.** Each Monday, buy coins gaining over both 7 and 28 days. Rank by the prior 28 days’ log return after removing the strongest day, divided by volatility. Require a positive result after that removal.

2. **Daily reversal.** At midnight UTC, buy a coin that lagged the group’s prior day median by at least one percentage point but gained in the last four hours. Favor the largest lag adjusted for volatility.

3. **Six-hour participation.** At each six-hour boundary, look for rising prices and above-normal volume versus the same six-hour slot over the prior four weeks. Rank positive demand by close location in the range, scaled by relative volume.

4. **Actual buying pressure.** On Binance only, replace the close-location estimate with the imbalance between buyer-initiated and seller-initiated base volume. Match the participation rule otherwise. Measure this separately from the USD results.

## Execution and the hindsight check

Compare a market buy with a limit buy 0.25% below the signal close, valid for one hour. Cancel a limit that would immediately cross the market. For a simulated fill require the low to trade at least 0.10% through the limit. No price improvement. Apply the full 0.60% fee on both sides in both cases. Use original market slippage of 0.05%, 0.07% and 0.115% for BTC, ETH and SOL and assume 0.15% for additional coins. Stops incur another 0.05%. Stress slippage and fees separately.

Use the V10 initial stop scale, 14-day daily volatility times the square root of three, bounded between 1.5% and 12%. Keep that stop fixed. Exit at the open of the final 15-minute candle in each window unless stopped sooner. Missing bars cancel pending orders and force open positions out at the next available open. Do not invent fills.

For each schedule, also let a hypothetical trader know which trades will win. Choose up to three positive trades after the fact, allowing the better entry method on each coin at the maximum risk budget. Ignore correlation and loss pauses to favor this hindsight calculation. Also give it the highest price in the window after entry as an optimistic exit. Compare these conditional ceilings with $50. Neither figure is a tradable return or a bound on other strategies.
