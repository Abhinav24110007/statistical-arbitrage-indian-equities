# Feature Dictionary: Master Research Dataset

All features in `data/master_research_dataset.csv` are constructed **strictly causally** using rolling window $W = 60$ trading days (unless otherwise noted) shifted by 1 day where required to prevent same-day look-ahead bias.

---

## 1. Identifiers

| Feature | Definition |
| :--- | :--- |
| `Date` | Trading date (`YYYY-MM-DD`), aligned to NSE calendar. |
| `pair_id` | Pair identifier (`SYMBOL_A_SYMBOL_B`). |
| `sector` | NSE sector classification of the pair. |

---

## 2. Pair-Level Rolling Features

| Feature | Mathematical Definition | Financial Intuition & Interpretation |
| :--- | :--- | :--- |
| `hedge_ratio` | $\hat{\beta}_t = \frac{\text{Cov}_{t-1, W}(p_A, p_B)}{\text{Var}_{t-1, W}(p_B)}$ | Causal OLS slope estimating units of $B$ per unit of $A$ to form a stationary spread. |
| `spread` | $S_t = p_{A,t} - (\hat{\alpha}_t + \hat{\beta}_t p_{B,t})$ | Log-price residual measuring relative mispricing between $A$ and $B$. |
| `spread_mean` | $\mu_{S,t} = \frac{1}{W}\sum_{i=1}^{W} S_{t-i}$ | Causal rolling equilibrium level of the spread. |
| `spread_std` | $\sigma_{S,t} = \text{std}(S_{t-W:t-1})$ | Causal rolling dispersion of the spread. |
| `z_score` | $Z_t = \frac{S_t - \mu_{S,t}}{\sigma_{S,t}}$ | Standardized mispricing in units of rolling standard deviations. |
| `spread_percentile` | $\text{PercentileRank}(S_t \mid S_{t-W:t-1}) \in [0, 1]$ | Non-parametric rank of current spread relative to recent history. |
| `rolling_vol_a`, `rolling_vol_b` | $\text{std}(r_{t-W+1:t}) \times \sqrt{252}$ | Annualized realized volatility of each leg. |
| `rolling_corr` | $\text{Corr}(r_{A, t-W+1:t}, r_{B, t-W+1:t})$ | Rolling return comovement; drops indicate idiosyncratic divergence. |
| `rolling_beta_stability` | $\text{std}(\hat{\beta}_{t-W+1:t})$ | Measures parameter instability of the hedge ratio. |
| `rolling_resid_vol` | $\text{std}(\Delta S_{t-W+1:t})$ | Short-term volatility of spread changes. |
| `rolling_resid_skew` | $\text{Skew}(S_{t-W+1:t})$ | Asymmetry of the spread distribution. |
| `rolling_resid_kurt` | $\text{ExcessKurt}(S_{t-W+1:t})$ | Tail heaviness of the spread distribution. |

---

## 3. Mean-Reversion Diagnostics

| Feature | Mathematical Definition | Financial Intuition & Interpretation |
| :--- | :--- | :--- |
| `ewm_spread_mean` | $\text{EWMA}_{t-1}(S, \text{span}=W)$ | Exponentially weighted spread mean placing higher weight on recent observations. |
| `ewm_spread_std` | $\text{EWMStd}_{t-1}(S, \text{span}=W)$ | Exponentially weighted spread volatility. |
| `rolling_half_life` | $-\ln(2) / \ln(1 + \hat{\theta}_{t-1, W})$ | Causal Ornstein-Uhlenbeck half-life (days); `NaN` when $\hat{\theta} \ge 0$ (non-reverting). |
| `rolling_hurst` | Slope of $\ln\text{std}(S_{t+\tau}-S_t)$ vs. $\ln\tau$ ($\tau \in [2,15]$) | Causal Hurst exponent; $H < 0.5$ indicates mean-reverting dynamics. |
| `rolling_vr_10` | $\text{Var}(S_{t+10}-S_t) / (10 \cdot \text{Var}(\Delta S_t))$ | Causal Lo-MacKinlay Variance Ratio; $VR(10) < 1$ indicates mean reversion. |

---

## 4. Market State Variables (Causal)

| Feature | Definition |
| :--- | :--- |
| `vix_level` | Daily closing level of India VIX (`^INDIAVIX`). |
| `vix_regime` | `Low`, `Medium`, or `High` based on `vix_level` vs. lagged 252-day 33rd/67th percentiles. |
| `high_vol_indicator` | Binary `1` if `vix_level` exceeds lagged 252-day median, else `0`. |
| `realized_vol_20` | 20-day annualized realized volatility of NIFTY 50 log returns. |
| `realized_vol_regime` | `Low`, `Medium`, or `High` based on `realized_vol_20` vs. lagged 252-day 33rd/67th percentiles. |
| `trend_regime` | `Uptrend` if NIFTY 50 Close $>$ lagged 50-day SMA, else `Downtrend`. |
| `bull_bear_regime` | `Bull` if NIFTY 50 Close $>$ lagged 200-day SMA, else `Bear`. |

---

## 5. Research-Only Logical Signal Indicators

| Feature | Definition |
| :--- | :--- |
| `long_entry_signal` | `1` if $Z_t < -2.0$, else `0`. |
| `short_entry_signal` | `1` if $Z_t > +2.0$, else `0`. |
| `exit_signal` | `1` if $|Z_t| \le 0.5$, else `0`. |
