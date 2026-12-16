# Feature Engineering & Signal Construction Report

---

## 1. Overview

`feature_engineering.py` constructs the master research dataset (`data/master_research_dataset.csv`) for the **6 statistically valid research pairs** identified in `pair_selection.py`:
- `TATASTEEL_HINDALCO` (Metals)
- `KOTAKBANK_BAJFINANCE` (Financial Services)
- `HDFCBANK_KOTAKBANK` (Financial Services)
- `HDFCBANK_BAJFINANCE` (Financial Services)
- `ULTRACEMCO_ADANIPORTS` (Cement & Infra)
- `SBIN_AXISBANK` (Financial Services)

Total dataset dimensions: **16,242 rows** (6 pairs $\times$ 2,707 common trading days from `2015-01-02` to `2025-12-30`) and **31 columns**. No returns, PnL, trade simulations, or threshold optimizations are computed.

---

## 2. Causal Construction & Assumptions

1. **Zero Look-Ahead Bias:** Every rolling parameter ($\hat{\alpha}_t, \hat{\beta}_t, \mu_{S,t}, \sigma_{S,t}$, EWM moments, rolling half-life, Hurst, $VR(10)$, and market regime quantiles/SMAs) is explicitly shifted by 1 trading day (`.shift(1)`) so that time-$t$ features depend strictly on information available through $t-1$ (plus time-$t$ price for $S_t$ and $Z_t$).
2. **Default Rolling Window:** $W = 60$ trading days (~3 months), configurable via `--window`.
3. **Baseline Signal Thresholds:** Logical indicators use fixed, unoptimized research baselines ($z_{\text{entry}} = \pm 2.0$, $z_{\text{exit}} = 0.5$).

---

## 3. Validation & Missing-Value Report

Automated integrity checks from `data/feature_validation_report.json`:

- **Duplicated `(pair_id, Date)` Rows:** `0`
- **Chronological Ordering (`Date` monotonic increasing per pair):** `True`
- **Missing Values:** All `NaN` counts are strictly attributable to causal warm-up windows:
  - `hedge_ratio`, `spread`, `rolling_vol_a/b`, `rolling_corr`, `vix_regime`, `high_vol_indicator`: `360` (`60` days $\times$ 6 pairs).
  - `spread_mean`, `spread_std`, `z_score`, `ewm_spread_mean`, `ewm_spread_std`, `rolling_hurst`, `rolling_vr_10`: `720` (`120` days $\times$ 6 pairs due to nested 60-day spread + 60-day moment window).
  - `rolling_half_life`: `778` (includes `58` pair-days where $\hat{\theta} \ge 0$, i.e., locally non-reverting).
  - `bull_bear_regime`: `1,200` (`200`-day SMA warm-up $\times$ 6 pairs).
  - `long_entry_signal`, `short_entry_signal`, `exit_signal`, `vix_level`: `0`.

---

## 4. Limitations

- **Warm-Up Period:** The first ~120–200 trading days per pair contain `NaN` values for nested rolling diagnostics and 200-day trend regimes and must be excluded from downstream empirical tests.
- **Short-Window Noise:** Estimating Hurst exponent and OU half-life over 60-day windows introduces higher estimation variance than full-sample estimates, which will be tested in sensitivity experiments.
