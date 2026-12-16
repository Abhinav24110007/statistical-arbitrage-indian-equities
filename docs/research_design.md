# Research Specification: Statistical Arbitrage — Mean Reversion & Pairs Trading in Indian Equities

---

## 1. Project Objective

The objective of this empirical quantitative research project is to rigorously investigate the existence, statistical stability, and economic exploitability of cointegration-based mean reversion (pairs trading) within the Indian equity market (NSE).

Designed to meet the analytical standards of quantitative trading and research interviews (e.g., IMC, Optiver, Flow Traders, SIG, Da Vinci, Graviton, Quadeye, Jane Street), this study prioritizes statistical rigor, hypothesis-driven experimentation, financial intuition, and out-of-sample robustness over software engineering or production system design. The final output will be structured as an academic quantitative research paper rather than a trading bot.

---

## 2. Background & Motivation

Statistical arbitrage—and specifically pairs trading—relies on the economic intuition that two assets sharing common fundamental drivers (such as sector exposure, regulatory environment, input costs, or macroeconomic sensitivity) should maintain a long-run equilibrium relationship. While individual equity prices are typically non-stationary integrated processes of order one, $I(1)$, a linear combination of two cointegrated equities forms a stationary $I(0)$ spread. Temporary divergences from this equilibrium, driven by liquidity shocks, idiosyncratic order flow, or short-term sentiment, create mean-reverting trading opportunities.

Indian equities (listed on the National Stock Exchange, NSE) present a compelling empirical laboratory for this phenomenon:
- **Sectoral Concentration:** Key sectors such as Private/Public Banking, IT Services, Pharmaceuticals, Metals, and Automobiles feature multiple large-cap, liquid peers with high fundamental overlap.
- **Market Microstructure & Retail Participation:** Elevated retail participation and periodic liquidity imbalances in emerging markets can amplify short-term price dislocations relative to developed markets.
- **Short-Selling & Transaction Cost Frictions:** Unlike US equities, Indian equities face stricter short-selling constraints (e.g., Securities Lending and Borrowing Mechanism [SLBM] frictions, intraday vs. positional shorting via single-stock futures) and non-trivial statutory costs (STT, stamp duty, SEBI/exchange fees). Evaluating whether gross statistical alpha survives realistic Indian market frictions is essential to distinguishing genuine market inefficiency from paper-trading artifacts.

---

## 3. Research Questions

This study is structured around eight core empirical questions:

1. **Cointegration Prevalence:** Which Indian large-cap stock pairs (within and across sectors) exhibit statistically significant cointegration over historical estimation windows?
2. **Out-of-Sample Persistence:** Does in-sample cointegration persist out-of-sample, or does structural break / regime shift cause widespread cointegration breakdown?
3. **Economic Significance:** Can a z-score-based mean-reversion strategy generate statistically significant excess returns (and positive risk-adjusted returns) after accounting for realistic Indian equity transaction costs?
4. **Threshold Optimization & Overfitting:** Which entry and exit z-score thresholds optimize risk-adjusted performance, and are these optima stable out-of-sample?
5. **Parameter Sensitivity:** How sensitive are spread stationarity, signal frequency, and strategy Sharpe ratio to the rolling-window length used for hedge ratio and z-score estimation?
6. **Sectoral Stability:** Which NSE sectors (e.g., Banking, IT, Pharma, Metals, Energy, FMCG) produce the most stable and profitable cointegrated pairs, and what economic mechanisms explain these differences?
7. **Mean-Reversion Speed:** How quickly do cointegrated spreads mean revert (measured via Ornstein-Uhlenbeck half-life), and how does half-life relate to trade holding periods and realized profitability?
8. **Volatility Regime Dependence:** Does broader market volatility (measured via India VIX) affect spread mean-reversion quality, tail risk, and strategy performance?

---

## 4. Research Hypotheses

Each research question maps to a formal, testable hypothesis:

- **$H_1$ (Intra-Sector Cointegration):** Stock pairs within the same NSE sector exhibit a significantly higher incidence of statistically significant cointegration ($p < 0.05$) than randomly matched cross-sector pairs, due to shared fundamental risk factors.
- **$H_2$ (Out-of-Sample Decay):** A substantial fraction of pairs that pass in-sample cointegration tests will fail out-of-sample stationarity tests, leading to performance decay unless pairs are dynamically re-tested or filtered by half-life.
- **$H_3$ (Net Excess Return):** A disciplined z-score mean-reversion strategy applied to validated cointegrated pairs generates positive risk-adjusted excess returns (Sharpe ratio $> 0$, statistically significant positive mean trade return), though net profitability is highly sensitive to transaction costs and turnover.
- **$H_4$ (Threshold Trade-off):** Moderate entry thresholds (e.g., $|z| \in [1.5, 2.5]$) outperform extreme thresholds ($|z| > 3.0$, too few trades / structural break risk) and tight thresholds ($|z| < 1.0$, excessive turnover and transaction cost drag).
- **$H_5$ (Window Length Trade-off):** Shorter rolling windows adapt faster to regime shifts but introduce higher estimation variance in the hedge ratio and z-score; intermediate windows (e.g., 60–120 trading days) balance bias and variance.
- **$H_6$ (Sectoral Heterogeneity):** Sectors with homogeneous business models and common macro drivers (e.g., IT Services, Banking) exhibit shorter half-lives and higher out-of-sample cointegration persistence than conglomerate-heavy or idiosyncratic sectors.
- **$H_7$ (Half-Life & Profitability):** Pairs with shorter estimated Ornstein-Uhlenbeck half-lives (e.g., 5–20 trading days) yield higher capital efficiency and Sharpe ratios than slow-reverting pairs.
- **$H_8$ (Volatility Regime Effect):** Elevated market volatility (high India VIX regimes) increases spread dispersion and widens entry opportunities, but simultaneously elevates tail risk and cointegration breakdown probability, reducing risk-adjusted returns during extreme stress regimes.

---

## 5. Required Datasets

All data will be sourced from publicly available, verifiable repositories:

1. **Equity Price & Volume Data:**
   - **Universe:** Constituents of the **NIFTY 50** and **NIFTY 100** (or top liquid NSE stocks by market capitalization and average daily turnover) to ensure high liquidity and minimize survivorship/illiquidity distortion.
   - **Frequency & Horizon:** Daily OHLCV and **Adjusted Close** prices (adjusted for splits, bonuses, and dividends) spanning at least 8–10 years (e.g., 2015–2025) to capture multiple market cycles (bull markets, 2020 COVID-19 crash, post-2021 rate-hike cycle).
   - **Source:** Publicly available NSE historical data / Yahoo Finance (`yfinance` public endpoints).
2. **Sectoral Classification:**
   - Official NSE sectoral indices / industry classification (e.g., NIFTY Bank, NIFTY IT, NIFTY Pharma, NIFTY Metal, NIFTY Auto, NIFTY FMCG, NIFTY Energy).
3. **Market Benchmark & Volatility:**
   - **NIFTY 50 Index** daily closing values (for market beta and benchmark comparison).
   - **India VIX** daily closing values (for volatility regime conditioning).
4. **Risk-Free Rate:**
   - Indian 91-day Treasury Bill yield or MIBOR (from RBI / CCIL public data) for computing excess returns and Sharpe ratios.

---

## 6. Variables to be Constructed

1. **Log Prices:** $p_{i,t} = \ln(P_{i,t})$ where $P_{i,t}$ is the adjusted close price of stock $i$ at time $t$.
2. **Log Returns:** $r_{i,t} = p_{i,t} - p_{i,t-1}$.
3. **Hedge Ratio ($\beta_t$):** Estimated via Ordinary Least Squares (OLS) regression of $p_{A,t} = \alpha + \beta p_{B,t} + \epsilon_t$ over a formation window (static or rolling).
4. **Spread ($S_t$):** $S_t = p_{A,t} - (\hat{\alpha}_t + \hat{\beta}_t p_{B,t})$.
5. **Rolling Z-Score ($Z_t$):**
   $$Z_t = \frac{S_t - \mu_{S, t, W}}{\sigma_{S, t, W}}$$
   where $\mu_{S, t, W}$ and $\sigma_{S, t, W}$ are the rolling mean and standard deviation of the spread over lookback window $W$.
6. **Ornstein-Uhlenbeck (OU) Half-Life ($\tau_{1/2}$):** Estimated from the discrete-time AR(1) / OU regression $\Delta S_t = \theta (\mu - S_{t-1}) + \eta_t$, where $\tau_{1/2} = -\frac{\ln(2)}{\ln(1 + \hat{\lambda})}$ (or $-\ln(2)/\hat{\theta}$ in continuous-time approximation).
7. **Strategy Position ($q_t \in \{-1, 0, +1\}$):** Dollar-neutral or beta-neutral position indicator determined by entry/exit z-score thresholds and stop-loss rules.
8. **Gross & Net Strategy Returns:** Daily mark-to-market portfolio returns before and after estimated Indian transaction costs (brokerage, STT, exchange fees, stamp duty, and slippage).
9. **Volatility Regime Indicator:** Binary or tercile classification based on India VIX levels (e.g., Low, Medium, High VIX).

---

## 7. Research Methodology

The empirical pipeline will follow a strict **no-lookahead bias** walk-forward framework:

1. **Universe & Data Hygiene:**
   - Filter for stocks with complete or near-complete trading history over the sample, handling missing dates, corporate actions, and delistings transparently.
   - Group stocks into their respective NSE sectors.
2. **Pair Selection & Formation (In-Sample):**
   - Within each sector (and across a control group of cross-sector pairs), test all candidate pairs $(A, B)$ for $I(1)$ non-stationarity of individual log-price series, followed by cointegration testing over a fixed formation window (e.g., 252 trading days / 1 year).
   - Rank and filter pairs based on cointegration $p$-value, ADF test statistic, and estimated OU half-life (e.g., requiring $\tau_{1/2} \in [2, 30]$ days).
3. **Out-of-Sample Trading & Walk-Forward Validation:**
   - Freeze or roll the hedge ratio $\hat{\beta}_t$ strictly using past data $[t-W, t-1]$ to compute $S_t$ and $Z_t$ at time $t$.
   - Execute simulated trades at $t$ (or $t+1$ open/close to test execution lag sensitivity):
     - Enter **Short Spread** (short $A$, long $\beta B$) when $Z_t > +z_{\text{entry}}$.
     - Enter **Long Spread** (long $A$, short $\beta B$) when $Z_t < -z_{\text{entry}}$.
     - Exit when $Z_t$ crosses $z_{\text{exit}}$ (e.g., $0$ or $\pm 0.5$).
     - Apply optional stop-loss at $|Z_t| > z_{\text{stop}}$ to mitigate structural break tail risk.
   - Roll the formation/trading cycle forward (e.g., 12-month formation, 6-month out-of-sample trading) across the full 10-year sample.
4. **Transaction Cost & Friction Modeling:**
   - Model realistic round-trip costs for Indian equities (e.g., 10–25 bps per leg for cash/futures execution) and evaluate strategy breakeven cost thresholds.

---

## 8. Planned Statistical Tests

1. **Unit Root Tests (Pre-condition):**
   - **Augmented Dickey-Fuller (ADF)** test and **KPSS** test on individual log-price series to confirm $I(1)$ behavior.
2. **Cointegration Tests:**
   - **Engle-Granger Two-Step Method:** OLS regression followed by ADF test on residuals (with MacKinnon critical values).
   - **Johansen Cointegration Test:** Trace and Maximum Eigenvalue statistics to verify rank $r = 1$ and check symmetry/directionality invariance.
3. **Spread Stationarity & Mean-Reversion:**
   - **Hurst Exponent ($H$):** Verify $H < 0.5$ (anti-persistent / mean-reverting behavior) vs. $H = 0.5$ (random walk).
   - **Variance Ratio Test:** Lo-MacKinlay variance ratio to test for mean reversion across horizons.
4. **Strategy Performance & Significance:**
   - **One-Sample t-test & Wilcoxon Signed-Rank Test:** Test whether mean daily/trade excess returns are significantly greater than zero.
   - **Bootstrap / Monte Carlo Permutation Test:** Shuffle trade entry signals or return series to establish an empirical null distribution for the Sharpe ratio and p-value.
   - **Factor Regression (CAPM / Market Neutrality):** Regress strategy returns against NIFTY 50 excess returns to verify $\beta_{\text{market}} \approx 0$ and test for statistically significant $\alpha$.

---

## 9. Planned Experiments

1. **Experiment 1 — Intra-Sector vs. Cross-Sector Cointegration:** Compare the proportion of cointegrated pairs and out-of-sample survival rates across NSE sectors vs. random cross-sector pairs.
2. **Experiment 2 — Out-of-Sample Persistence & Half-Life Filtering:** Measure the decay of cointegration $p$-values from formation to trading periods, and test whether filtering by OU half-life improves out-of-sample Sharpe ratio.
3. **Experiment 3 — Z-Score Threshold Grid & Surface Analysis:** Evaluate a grid of $z_{\text{entry}} \in \{1.0, 1.5, 2.0, 2.5, 3.0\}$ and $z_{\text{exit}} \in \{0.0, 0.25, 0.5\}$, analyzing return, Sharpe ratio, win rate, and turnover trade-offs.
4. **Experiment 4 — Rolling-Window Sensitivity:** Vary lookback window $W \in \{20, 40, 60, 90, 120, 252\}$ trading days to quantify the bias-variance trade-off in hedge ratio and z-score estimation.
5. **Experiment 5 — Transaction Cost & Execution Lag Stress Test:** Evaluate net Sharpe ratio across transaction cost assumptions (0, 5, 10, 15, 20, 30 bps per leg) and compare same-day close vs. next-day execution.
6. **Experiment 6 — Volatility Regime Conditioning:** Partition performance by India VIX terciles (Low, Medium, High) to test how macro volatility affects mean-reversion speed, drawdown, and tail risk.

---

## 10. Expected Deliverables

1. **Research Specification (`research_specification.md`):** This foundational planning document.
2. **Empirical Analysis & Reproducible Research Notebooks/Scripts:** Clean, well-documented, modular analytical scripts/notebooks executing the data pipeline, statistical tests, and walk-forward experiments.
3. **Statistical & Visual Evidence:** Publication-quality tables and figures (cointegration heatmaps, spread & z-score diagnostics, half-life distributions, Sharpe surfaces, drawdown curves, regime-conditioned performance).
4. **Final Quantitative Research Paper:** A formal academic-style empirical paper (PDF/Markdown) synthesizing methodology, statistical results, financial interpretation, robustness checks, and interview-ready conclusions.

---

## 11. Limitations

- **Survivorship Bias:** Using current NIFTY 50/100 constituents over a 10-year lookback introduces survivorship bias unless historical index constituents are reconstructed.
- **Short-Selling Constraints in India:** Cash-market shorting overnight is restricted to SLBM; practical positional pairs trading in India typically relies on Single-Stock Futures (SSF), which introduces rollover costs and lot-size discreteness.
- **Structural Breaks & Regime Shifts:** Static OLS hedge ratios can break down during company-specific shocks (e.g., earnings surprises, regulatory actions, M&A), causing unbounded spread divergence.
- **Data Frequency:** Daily closing prices mask intraday mean-reversion opportunities and intraday bid-ask bounce / slippage.

---

## 12. Project Scope

**In Scope:**
- Empirical statistical analysis of daily NSE large-cap equities.
- Cointegration, stationarity, and Ornstein-Uhlenbeck mean-reversion modeling.
- Walk-forward backtesting with realistic Indian transaction cost assumptions.
- Sensitivity, robustness, and volatility-regime analyses.
- Academic-style quantitative research paper.

**Out of Scope:**
- Production trading infrastructure, order management systems (OMS), or broker APIs.
- High-frequency / tick-level / intraday microstructure modeling.
- Real-time execution engines, databases, web dashboards, or cloud deployment.
- Live capital allocation.
