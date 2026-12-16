# Statistical Analysis & Interpretation

---

## 1. Hypothesis Testing, Effect Sizes & Bootstrap Confidence Intervals

For every pair and the equal-weight portfolio in Experiment 1, we test $H_0: \mu_{\text{excess}} = 0$ (where excess return is net strategy return minus the `6.50%` p.a. Indian 91-day T-bill rate) using a one-sample $t$-test, Cohen's $d$ effect size, and 500-sample bootstrap 95% confidence intervals for the Sharpe ratio:

| Pair | $t$-stat | $p$-value | Cohen's $d$ | Sharpe 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: |
| `TATASTEEL_HINDALCO` | -2.774 | 0.0056 | -0.0533 | `[-1.397, -0.226]` |
| `KOTAKBANK_BAJFINANCE` | -2.244 | 0.0249 | -0.0431 | `[-1.308, -0.060]` |
| `HDFCBANK_KOTAKBANK` | -2.210 | 0.0272 | -0.0425 | `[-1.236, -0.088]` |
| `HDFCBANK_BAJFINANCE` | -2.185 | 0.0289 | -0.0420 | `[-1.191, -0.082]` |
| `ULTRACEMCO_ADANIPORTS` | -2.369 | 0.0179 | -0.0455 | `[-1.301, -0.128]` |
| `SBIN_AXISBANK` | -2.116 | 0.0344 | -0.0407 | `[-1.191, +0.022]` |
| **Equal-Weight Portfolio** | **-5.133** | **0.0000** | **-0.0987** | **`[-2.130, -0.916]`** |

---

## 2. Practical Interpretation

1. **The High Risk-Free Rate Hurdle in Emerging Markets:** Although `HDFCBANK_KOTAKBANK` achieves a `71.19%` win rate, `1.74` profit factor, and `+1.35%` net CAGR, and the 252-day window portfolio achieves `+1.73%` net CAGR, **excess returns over India's 6.50% risk-free rate are statistically negative** ($p < 0.05$). In unlevered cash-equity pairs trading, low-volatility spread alpha (`~1–2%` p.a.) cannot clear a `6.50%` T-bill hurdle without leverage or futures margin efficiency.
2. **Estimation Variance vs. Adaptability:** Experiment 3 demonstrates that short rolling windows ($W=20$) suffer severe hedge-ratio noise (`-3.32%` CAGR, `-31.90%` MaxDD), whereas $W=252$ stabilizes the cointegrating vector (`+1.73%` CAGR, `-12.45%` MaxDD).
3. **Sweet-Spot Volatility Regimes:** Experiment 4 reveals that **Medium** India VIX (`+1.16%` ann. return) and **Medium** realized volatility (`+2.12%` ann. return) outperform both Low-vol (insufficient spread dispersion) and High-vol/Bear regimes (structural breaks and `-3.19%` ann. return).
4. **Out-of-Sample Resilience:** Experiment 6 shows no in-sample overfitting: Out-of-Sample (`2021–2025`) outperforms In-Sample (`2015–2020`) with `+1.25%` CAGR and `-6.73%` MaxDD.

---

## 3. Limitations

- **Unlevered Capital Assumption:** Returns are computed on unlevered beta-normalized notional; in practice, institutional desks trade pairs via Single-Stock Futures (SSF) with margin, which alters capital efficiency and financing.
- **Static Thresholds:** Fixed $z_{\text{entry}} = 2.0$ without stop-losses exposes the strategy to tail drawdowns during structural breaks (e.g., `TATASTEEL_HINDALCO` `-46.54%` MaxDD).
