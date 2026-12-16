# Pair Selection & Statistical Foundation Report

---

## 1. Methodology

Using the cleaned, aligned daily adjusted closing prices (`2,707` trading days from `2015-01-02` to `2025-12-30`) for 40 liquid NSE large-cap equities, we evaluate all **83 intra-sector candidate pairs** across 8 NSE sectors.

1. **Transformation:** Daily log prices $p_{i,t} = \ln(P_{i,t})$ and daily log returns $r_{i,t} = p_{i,t} - p_{i,t-1}$ are computed for each equity.
2. **Hedge Ratio & Spread Construction:** For each pair $(A, B)$, we estimate the static OLS cointegrating regression $p_{A,t} = \alpha + \beta p_{B,t} + \epsilon_t$ and extract the spread $S_t = p_{A,t} - (\hat{\alpha} + \hat{\beta} p_{B,t})$.
3. **Statistical Battery:** Each pair is tested for return comovement (Pearson, Spearman), cointegration (Engle-Granger, Johansen), spread stationarity (ADF, KPSS), mean-reversion dynamics (Hurst exponent, Lo-MacKinlay Variance Ratio, Ornstein-Uhlenbeck half-life), and split-sample stability (first-half vs. second-half Engle-Granger $p$-values).

No trading signals, z-scores, or backtests are performed in this module.

---

## 2. Statistical Definitions

- **Engle-Granger Cointegration Test:** Two-step residual-based test where $H_0$ is no cointegration ($p < 0.05$ rejects $H_0$).
- **Johansen Cointegration Test:** Vector Error Correction Model (VECM) likelihood-ratio test on $[p_{A,t}, p_{B,t}]$. A Trace statistic exceeding the 95% critical value ($15.4943$) rejects $r = 0$ in favor of at least one cointegrating vector.
- **Augmented Dickey-Fuller (ADF) Test:** Unit-root test on $S_t$ ($H_0$: unit root / non-stationary; $p < 0.05$ supports stationarity).
- **KPSS Test:** Complementary stationarity test ($H_0$: level stationarity; $p > 0.05$ fails to reject stationarity).
- **Hurst Exponent ($H$):** Estimated via $\text{Var}(S_{t+\tau} - S_t) \propto \tau^{2H}$ for $\tau \in [2, 20]$. $H < 0.5$ indicates anti-persistent (mean-reverting) behavior; $H = 0.5$ indicates a random walk.
- **Lo-MacKinlay Variance Ratio ($VR(q)$):** Ratio $\frac{\text{Var}(S_{t+q} - S_t)}{q \cdot \text{Var}(S_{t+1} - S_t)}$ at $q = 10$. $VR(10) < 1$ indicates mean reversion.
- **Ornstein-Uhlenbeck Half-Life ($\tau_{1/2}$):** Estimated from $\Delta S_t = c + \theta S_{t-1} + \eta_t$ as $\tau_{1/2} = -\frac{\ln(2)}{\ln(1 + \hat{\theta})}$ trading days.

---

## 3. Assumptions

1. **Linearity & Constant Hedge Ratio:** Full-sample OLS assumes a time-invariant cointegrating vector $(\alpha, \beta)$ for initial screening; time-varying hedge ratios will be examined in walk-forward experiments.
2. **Integrated Order $I(1)$:** Individual log-price series are assumed $I(1)$ processes.
3. **Intra-Sector Focus:** Restricting primary candidates to intra-sector pairs reduces spurious cointegration by enforcing shared fundamental risk factors.

---

## 4. Ranking Methodology

Candidate pairs are first filtered by strict statistical validity criteria:
- $p_{\text{EG}} < 0.10$, $p_{\text{ADF}} < 0.10$, $1 < \tau_{1/2} \le 60$ trading days, and $H < 0.50$.

All pairs are then scored on a $[0, 100]$ composite scale:
- **Cointegration Strength (35%):** $0.7(1 - p_{\text{EG}}) + 0.3 \cdot \mathbb{I}(\text{Johansen Trace Pass})$.
- **Stationarity (25%):** $0.4(1 - p_{\text{ADF}}) + 0.3 \cdot \mathbb{I}(p_{\text{KPSS}} > 0.05) + 0.3 \cdot \frac{0.5 - \min(H, 0.5)}{0.5}$.
- **Mean-Reversion Speed (20%):** $\exp(-\tau_{1/2} / 25)$ for $\tau_{1/2} \in (1, 120]$.
- **Split-Sample Stability (20%):** $\frac{1}{2}[(1 - p_{\text{EG}, H_1}) + (1 - p_{\text{EG}, H_2})]$.

---

## 5. Top Candidate Pairs

Out of 83 intra-sector pairs, **6 pairs** passed all strict statistical validity filters. The top 10 ranked pairs are reported below:

| Rank | Pair | Sector | Corr (P) | $\beta_{\text{OLS}}$ | EG $p$-val | Joh. Trace | ADF $p$-val | KPSS $p$-val | Hurst $H$ | $VR(10)$ | Half-Life (d) | Score | Valid |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **TATASTEEL – HINDALCO** | Metals | 0.6933 | 1.0449 | 0.0028 | 17.41 (Pass) | 0.0005 | 0.0921 | 0.4727 | 0.9284 | 50.33 | **74.29** | Yes |
| 2 | **KOTAKBANK – BAJFINANCE** | Financial Services | 0.4492 | 0.3968 | 0.0014 | 36.47 (Pass) | 0.0002 | 0.0369 | 0.3929 | 0.7760 | 28.77 | **72.26** | Yes |
| 3 | **HDFCBANK – KOTAKBANK** | Financial Services | 0.5806 | 1.1159 | 0.0006 | 25.72 (Pass) | 0.0001 | 0.0100 | 0.3971 | 0.7825 | 39.74 | **69.61** | Yes |
| 4 | **HDFCBANK – BAJFINANCE** | Financial Services | 0.4585 | 0.4519 | 0.0008 | 32.55 (Pass) | 0.0001 | 0.0406 | 0.4219 | 0.8032 | 40.99 | **67.40** | Yes |
| 5 | **ULTRACEMCO – ADANIPORTS** | Cement & Infra | 0.3944 | 0.7659 | 0.0014 | 24.20 (Pass) | 0.0002 | 0.0331 | 0.4192 | 0.8483 | 50.84 | **67.39** | Yes |
| 6 | **SBIN – AXISBANK** | Financial Services | 0.5641 | 1.4539 | 0.0030 | 21.37 (Pass) | 0.0005 | 0.0100 | 0.4316 | 0.8536 | 52.89 | **66.80** | Yes |
| 7 | EICHERMOT – HEROMOTOCO | Auto | 0.4002 | 1.1723 | 0.0078 | 16.37 (Pass) | 0.0015 | 0.0100 | 0.4559 | 0.8594 | 67.63 | 63.62 | No |
| 8 | M&M – EICHERMOT | Auto | 0.4320 | 1.4521 | 0.0737 | 15.75 (Pass) | 0.0211 | 0.0100 | 0.4330 | 0.9047 | 74.88 | 61.64 | No |
| 9 | GRASIM – ADANIPORTS | Cement & Infra | 0.3931 | 0.8852 | 0.0117 | 14.01 (Fail) | 0.0025 | 0.0768 | 0.4433 | 0.8599 | 69.86 | 59.33 | No |
| 10 | HDFCBANK – ICICIBANK | Financial Services | 0.5175 | 0.6362 | 0.2405 | 15.56 (Pass) | 0.0902 | 0.0100 | 0.4237 | 0.7688 | 143.19 | 57.82 | No |

---

## 6. Interpretation of Selected Pairs

1. **TATASTEEL – HINDALCO (Metals):** Highest composite score (`74.29`) and highest return correlation (`0.6933`). Both are integrated Indian industrial metal producers exposed to global commodity cycles, Chinese demand, and domestic infrastructure capex. Crucially, it is the only top pair that passes **both** ADF ($p = 0.0005$) and KPSS ($p = 0.0921 > 0.05$), with consistent split-half cointegration ($p_{H1} = 0.0687$, $p_{H2} = 0.0527$).
2. **KOTAKBANK – BAJFINANCE (Financial Services):** Fastest mean reversion among valid pairs ($\tau_{1/2} = 28.77$ days), strongest Johansen Trace statistic (`36.47`), lowest Hurst exponent (`0.3929`), and lowest Variance Ratio (`0.7760`). Both are premier Indian private-sector credit franchises sensitive to RBI rate cycles and domestic credit growth.
3. **HDFCBANK – KOTAKBANK (Financial Services):** Strongest Engle-Granger cointegration ($p = 0.0006$) and consistent split-half stability ($p_{H1} = 0.0352$, $p_{H2} = 0.0647$). Both are high-quality private-sector banks with comparable deposit franchises and regulatory regimes.
4. **HDFCBANK – BAJFINANCE (Financial Services):** Strong full-sample cointegration ($p = 0.0008$, Johansen `32.55`) and moderate half-life (`40.99` days), though first-half cointegration is weaker ($p_{H1} = 0.1701$), making it a useful test case for out-of-sample regime sensitivity.
5. **ULTRACEMCO – ADANIPORTS (Cement & Infra):** Strong full-sample cointegration ($p = 0.0014$) and split-half consistency ($p_{H1} = 0.0912$, $p_{H2} = 0.0495$), driven by shared exposure to Indian infrastructure and capital expenditure cycles.
6. **SBIN – AXISBANK (Financial Services):** Solid cointegration ($p = 0.0030$, Johansen `21.37`) linking India's largest PSU bank with a major private corporate/retail bank, with a `52.89`-day half-life.

---

## 7. Limitations of the Statistical Selection Process

- **Full-Sample Lookahead in Screening:** Evaluating cointegration over the entire 2015–2025 sample is appropriate for *in-sample structural discovery*, but cannot be used directly for trading; later experiments must use strict walk-forward formation windows.
- **Multiple Hypothesis Testing:** Testing 83 pairs simultaneously increases the family-wise error rate; some pairs may pass $p < 0.05$ by chance.
- **KPSS Sensitivity:** Several pairs pass ADF ($p < 0.001$) but fail KPSS ($p < 0.05$), indicating that while spreads are mean-reverting over long horizons, they may exhibit slow local drift or regime shifts.
