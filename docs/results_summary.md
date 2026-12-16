# Empirical Backtesting & Experiment Results

---

## Backtest Methodology & Causal Assumptions

All experiments are executed via `run_experiments.py` using a strictly causal walk-forward engine:
- **Zero Look-Ahead:** Rolling OLS $(\hat{\alpha}_t, \hat{\beta}_t)$, spread mean $\mu_{S,t}$, and spread std $\sigma_{S,t}$ are estimated over $[t-W, t-1]$ (`.shift(1)`).
- **Execution:** Signals generated at close $t$ are executed with a default **1-day delay** (`exec_delay = 1`).
- **Transaction & Financing Costs:** Baseline `10 bps` one-way commission/statutory cost + `5 bps` one-way slippage (`30 bps` round-trip per leg) + `2.0%` annualized short-borrow cost.
- **Excess Return Benchmark:** Sharpe ratios are computed relative to the `6.50%` p.a. Indian 91-day T-bill proxy.

---

## Experiment 1: Mean-Reversion Profitability (Baseline: $W=60$, $z_{\text{entry}}=2.0$, $z_{\text{exit}}=0.5$)

| Pair | CAGR (%) | Ann. Ret (%) | Ann. Vol (%) | Sharpe (vs 6.5%) | Sortino | Calmar | Max DD (%) | Win Rate (%) | Profit Factor | Avg Trade (%) | Avg Hold (d) | Trades |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TATASTEEL_HINDALCO` | -2.40 | -1.95 | 9.75 | -0.846 | -1.073 | -0.052 | -46.54 | 63.64 | 1.09 | 0.114 | 15.0 | 55 |
| `KOTAKBANK_BAJFINANCE` | -1.28 | -0.75 | 10.30 | -0.685 | -0.872 | -0.033 | -39.29 | 63.64 | 0.87 | -0.181 | 12.5 | 55 |
| `HDFCBANK_KOTAKBANK` | **1.35** | **1.59** | **6.98** | -0.674 | -0.903 | **0.105** | **-12.91** | 71.19 | **1.74** | **0.369** | 12.6 | 59 |
| `HDFCBANK_BAJFINANCE` | -0.44 | 0.01 | 9.44 | -0.667 | -0.815 | -0.010 | -44.56 | **72.13** | 1.15 | 0.162 | 11.4 | 61 |
| `ULTRACEMCO_ADANIPORTS` | -1.26 | -0.79 | 9.81 | -0.723 | -0.931 | -0.041 | -30.72 | 55.56 | 0.96 | -0.049 | 15.4 | 54 |
| `SBIN_AXISBANK` | -0.70 | -0.20 | 10.06 | -0.646 | -0.814 | -0.018 | -39.12 | 62.96 | 0.93 | -0.090 | 14.2 | 54 |
| **Equal-Weight Portfolio** | **-0.44** | **-0.35** | **4.24** | **-1.566** | **-1.618** | **-0.017** | **-25.24** | — | — | — | — | — |

![Cumulative Returns](figures/fig1_cumulative_returns.png)

---

## Experiment 2: Threshold Sensitivity

Portfolio Sharpe ratios across $z_{\text{entry}} \in \{1.0, 1.5, 2.0, 2.5, 3.0\}$ and $z_{\text{exit}} \in \{0.0, 0.25, 0.5, 0.75\}$ are visualized in `figures/fig2_threshold_heatmap.png` and saved in `data/exp2_threshold_sensitivity.csv`. Moderate-to-wide entry thresholds ($z_{\text{entry}} \in [2.0, 2.5]$) reduce turnover drag compared to tight thresholds ($z_{\text{entry}} = 1.0$).

![Threshold Heatmap](figures/fig2_threshold_heatmap.png)

---

## Experiment 3: Rolling-Window Sensitivity

| Window (Days) | Sharpe (vs 6.5%) | CAGR (%) | Max DD (%) | Ann. Vol (%) |
| :---: | :---: | :---: | :---: | :---: |
| 20 | -2.168 | -3.32 | -31.90 | 4.42 |
| 40 | -1.363 | 0.48 | -14.16 | 4.20 |
| 60 | -1.566 | -0.44 | -25.24 | 4.24 |
| 90 | -1.472 | -0.35 | -17.12 | 4.45 |
| 120 | -1.328 | 0.51 | -15.11 | 4.29 |
| **252** | **-1.136** | **1.73** | **-12.45** | **3.97** |

Longer estimation windows ($W = 120, 252$) substantially reduce hedge-ratio estimation variance, improving CAGR to `+1.73%` and halving Max Drawdown (`-12.45%` vs. `-31.90%` at $W=20$).

![Window Sensitivity](figures/fig3_window_sensitivity.png)

---

## Experiment 4: Market-Regime Analysis

| Regime Type | Regime | Trading Days | Sharpe (vs 6.5%) | Ann. Return (%) | Ann. Vol (%) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `vix_regime` | Low | 1052 | -2.182 | -0.96 | 3.33 |
| `vix_regime` | **Medium** | 839 | **-1.338** | **+1.16** | 3.84 |
| `vix_regime` | High | 756 | -1.310 | -1.20 | 5.72 |
| `bull_bear_regime` | Bull | 1954 | -1.698 | -0.08 | 3.76 |
| `bull_bear_regime` | Bear | 553 | -1.645 | -3.19 | 5.77 |
| `realized_vol_regime` | Low | 1032 | -2.120 | -1.20 | 3.54 |
| `realized_vol_regime` | **Medium** | 792 | **-1.145** | **+2.12** | 3.65 |
| `realized_vol_regime` | High | 803 | -1.429 | -1.72 | 5.61 |

![Regime Performance](figures/fig4_regime_performance.png)

---

## Experiment 5: Transaction-Cost Stress Testing

| Stress Dimension | Parameter Value | Sharpe (vs 6.5%) | CAGR (%) |
| :--- | :---: | :---: | :---: |
| One-Way Commission | 0 bps | -1.322 | **+0.61** |
| One-Way Commission | 5 bps | -1.444 | **+0.08** |
| One-Way Commission | 10 bps (Baseline) | -1.566 | -0.44 |
| One-Way Commission | 20 bps | -1.808 | -1.48 |
| One-Way Commission | 30 bps | -2.046 | -2.51 |
| Execution Delay | 0 days | -1.508 | -0.16 |
| Execution Delay | 1 day (Baseline) | -1.566 | -0.44 |
| Execution Delay | 2 days | -1.412 | +0.06 |

![Cost Stress Test](figures/fig5_cost_stress_test.png)

---

## Experiment 6: In-Sample vs. Out-of-Sample Evaluation

| Period | CAGR (%) | Ann. Return (%) | Ann. Vol (%) | Sharpe (vs 6.5%) | Max DD (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| In-Sample (`2015–2020`) | -1.83 | -1.74 | 4.73 | -1.698 | -20.40 |
| **Out-of-Sample (`2021–2025`)** | **+1.25** | **+1.30** | **3.58** | **-1.396** | **-6.73** |

![IS vs OOS](figures/fig6_is_vs_oos.png)
