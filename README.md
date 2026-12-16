# Statistical Arbitrage in Indian Equities

This repository investigates cointegration-based mean reversion and pairs trading across 40 liquid NSE large-cap equities from 2015 to 2025 (`2,707` trading days). The objective is to evaluate whether statistically valid intra-sector pairs generate economically significant excess returns under strictly causal walk-forward validation, a 1-day execution delay, and realistic Indian transaction and borrow costs.

## Overview & Motivation

Pairs trading relies on identifying two equities whose prices share a long-run equilibrium relationship (cointegration) and trading temporary divergences from that equilibrium. While widely studied in US equities, emerging markets such as India introduce distinct frictions: higher risk-free rates (~6.5% p.a.), short-selling constraints in the cash market, and non-trivial statutory transaction costs.

This repository investigates whether textbook z-score mean reversion generates statistically and economically significant excess returns in Indian equities under strictly causal walk-forward execution.

## Research Questions

1. Which intra-sector NSE stock pairs exhibit statistically significant cointegration?
2. How sensitive is spread stability to rolling-window length and entry/exit thresholds?
3. Does market volatility (India VIX) affect mean-reversion quality?
4. Do net returns survive realistic Indian transaction costs and clear the 6.5% risk-free rate?
5. Does in-sample performance (2015–2020) hold out-of-sample (2021–2025)?

## Dataset

- **Equities:** 40 liquid NSE large-cap stocks across 8 sectors (`Financial Services`, `IT`, `Pharma`, `Metals`, `Auto`, `FMCG`, `Energy`, `Cement & Infra`), daily adjusted OHLCV via Yahoo Finance (`2015-01-02` to `2025-12-30`, `2,707` common trading days).
- **Benchmark & Volatility:** NIFTY 50 (`^NSEI`) and India VIX (`^INDIAVIX`).
- **Risk-Free Rate:** `6.50%` annualized Indian 91-day T-bill proxy.

## Methodology

1. **Pair Selection (`src/pair_selection.py`):** Evaluates all 83 intra-sector pairs using Pearson/Spearman correlation, Engle-Granger and Johansen cointegration, ADF and KPSS stationarity tests, Hurst exponent, Lo-MacKinlay Variance Ratio, Ornstein-Uhlenbeck half-life, and split-half stability.
2. **Causal Feature Engineering (`src/feature_engineering.py`):** Constructs rolling OLS hedge ratios, z-scores, EWM moments, rolling half-life/Hurst/VR, and market-regime indicators, all lagged by 1 day (`.shift(1)`) to prevent look-ahead bias.
3. **Walk-Forward Backtesting (`src/run_experiments.py`):** Simulates trading with a 1-day execution delay, `10 bps` one-way commission, `5 bps` slippage, and `2.0%` annualized borrow cost across 6 experiments.

## Key Results

- **Pair Selection:** 6 of 83 intra-sector pairs passed all validity filters (`TATASTEEL–HINDALCO`, `KOTAKBANK–BAJFINANCE`, `HDFCBANK–KOTAKBANK`, `HDFCBANK–BAJFINANCE`, `ULTRACEMCO–ADANIPORTS`, `SBIN–AXISBANK`).
- **Baseline Profitability ($W=60$, $z_{\text{entry}}=2.0$, $z_{\text{exit}}=0.5$):** `HDFCBANK–KOTAKBANK` achieved `+1.35%` net CAGR, `71.19%` win rate, `1.74` profit factor, and `-12.91%` max drawdown. Equal-weight portfolio: `-0.44%` CAGR, `-25.24%` max drawdown.
- **Rolling Window Sensitivity:** Extending the estimation window from `60` to `252` days reduced hedge-ratio noise, lifting portfolio CAGR to `+1.73%` and cutting max drawdown to `-12.45%`.
- **Regime & OOS Behavior:** Medium India VIX (`+1.16%` ann. return) outperformed Low and High VIX regimes. Out-of-sample (`2021–2025`: `+1.25%` CAGR, `-6.73%` max drawdown) outperformed in-sample (`2015–2020`: `-1.83%` CAGR, `-20.40%` max drawdown).
- **Risk-Free Hurdle:** Against India's `6.50%` T-bill rate, unlevered cash-equity excess Sharpe ratios remained negative (`-1.566` portfolio, `95%` bootstrap CI `[-2.130, -0.916]`), underscoring the need for Single-Stock Futures margin efficiency in live deployment.

## Limitations & Future Work

- **Survivorship Bias:** Uses current large-cap NSE constituents over an 11-year lookback.
- **Cash vs. Futures:** Live Indian pairs trading relies on Single-Stock Futures (SSF) rather than cash-market shorting.
- **Future Extensions:** Kalman-filter dynamic hedge ratios, z-score stop-losses, and SSF rollover/margin modeling.

## Reproduction

```bash
pip install -r requirements.txt
python src/acquire_data.py --start-date 2015-01-01 --end-date 2025-12-31 --output-dir data
python src/pair_selection.py --data-dir data --top-n 10
python src/feature_engineering.py --data-dir data --window 60
python src/run_experiments.py --data-dir data --fig-dir plots
```

## Repository Structure

```text
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── src/
│   ├── acquire_data.py
│   ├── pair_selection.py
│   ├── feature_engineering.py
│   └── run_experiments.py
├── data/          # Cleaned & aligned market data
├── results/       # Pair selection & experiment CSVs
├── plots/         # Publication-quality figures
└── docs/          # Research specification & analysis reports
```
