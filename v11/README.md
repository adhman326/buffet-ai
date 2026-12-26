# Buffet AI V11

Historical simulation only. [Objective](OBJECTIVE.md) · [Results](RESULTS.md)

No variant reached the $50 weekly goal. The scripts use public data and cannot place orders. The bundled fetch.py and v10.py provide the historical data loader required by study11.py.

## Reproduce

From this directory in a fresh Python environment, run `python -m pip install -r requirements.txt`. Keep assertions enabled. Allow disk space for the five-year candle archive and temporary arrays.

```bash
export OPENBLAS_NUM_THREADS=1
python fetch.py cb 1980
python fetch.py bn 222
python market11.py
python study11.py USD Core Wide
python check11.py
```

The study checks base price and volume fingerprints. The wider archives are verified against their published SHA-256 files. USD is Coinbase BTC, ETH and SOL. Core uses the same assets quoted in USDT on Binance. Wide adds 12 Binance spot pairs. Only USD results apply directly to the dollar target. Market size, order quantity increments and fee tiers are modeled approximately.

The dollar-volume screen requires at least 28 million in trailing 28-day quote volume. For Coinbase, base volume times candle close approximates quote volume. Do not use the hindsight calculation to select trades.

The audit emits each row in this order. Orders filled, orders considered, total net, weekly mean, winning weeks, losing weeks, weeks reaching 50, maximum drawdown in percent, profit factor, net without five largest wins, final-year winning weeks, final-year weekly mean, net at double slippage, net at higher fees, gross, fees, gap exits, halt date, best week and the two resampling endpoints. The two hindsight rows each show average, weeks reaching 50 and maximum.
