"""
Feature Engineering & Signal Construction Module for Statistical Arbitrage Research.

Constructs strictly causal rolling pair features, mean-reversion diagnostics,
market state variables, and research-only logical signal indicators for the
statistically valid pairs selected in pair_selection.py.

No returns, PnL, trade simulations, or threshold optimizations are performed here.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from scipy import stats


def rolling_hurst_1d(arr: np.ndarray, max_lag: int = 15) -> float:
    """Estimate Hurst exponent on a 1D window."""
    if np.isnan(arr).any() or len(arr) < max_lag + 5:
        return np.nan
    lags = np.arange(2, max_lag + 1)
    tau = [np.std(arr[lag:] - arr[:-lag]) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if t > 0]
    if len(valid) < 3:
        return np.nan
    x = np.log([v[0] for v in valid])
    y = np.log([v[1] for v in valid])
    slope, _, _, _, _ = stats.linregress(x, y)
    return float(slope)


def rolling_vr_1d(arr: np.ndarray, q: int = 10) -> float:
    """Compute Variance Ratio VR(q) on a 1D spread window."""
    if np.isnan(arr).any() or len(arr) <= q + 2:
        return np.nan
    d1 = np.diff(arr)
    v1 = np.var(d1, ddof=1)
    if v1 == 0:
        return np.nan
    dq = arr[q:] - arr[:-q]
    vq = np.var(dq, ddof=1)
    return float(vq / (q * v1))


def rolling_halflife_1d(arr: np.ndarray) -> float:
    """Estimate Ornstein-Uhlenbeck half-life on a 1D spread window."""
    if np.isnan(arr).any() or len(arr) < 10:
        return np.nan
    s_lag = arr[:-1]
    ds = np.diff(arr)
    slope, _, _, _, _ = stats.linregress(s_lag, ds)
    if slope >= 0 or (1.0 + slope) <= 0:
        return np.nan
    hl = float(-np.log(2.0) / np.log(1.0 + slope))
    return min(hl, 252.0)


def build_market_state(nifty_df: pd.DataFrame, vix_df: pd.DataFrame) -> pd.DataFrame:
    """Construct strictly causal market state variables from NIFTY 50 and India VIX."""
    mkt = pd.DataFrame(index=nifty_df.index)
    nifty_close = nifty_df["Close"]
    nifty_ret = np.log(nifty_close).diff()

    mkt["vix_level"] = vix_df["Close"]
    vix_q33 = mkt["vix_level"].rolling(252, min_periods=60).quantile(0.33).shift(1)
    vix_q67 = mkt["vix_level"].rolling(252, min_periods=60).quantile(0.67).shift(1)
    vix_med = mkt["vix_level"].rolling(252, min_periods=60).median().shift(1)

    mkt["vix_regime"] = np.where(
        mkt["vix_level"] <= vix_q33,
        "Low",
        np.where(mkt["vix_level"] >= vix_q67, "High", "Medium"),
    )
    mkt.loc[vix_q33.isna(), "vix_regime"] = np.nan
    mkt["high_vol_indicator"] = (mkt["vix_level"] > vix_med).astype(float)
    mkt.loc[vix_med.isna(), "high_vol_indicator"] = np.nan

    mkt["realized_vol_20"] = nifty_ret.rolling(20).std() * np.sqrt(252)
    rv_q33 = mkt["realized_vol_20"].rolling(252, min_periods=60).quantile(0.33).shift(1)
    rv_q67 = mkt["realized_vol_20"].rolling(252, min_periods=60).quantile(0.67).shift(1)
    mkt["realized_vol_regime"] = np.where(
        mkt["realized_vol_20"] <= rv_q33,
        "Low",
        np.where(mkt["realized_vol_20"] >= rv_q67, "High", "Medium"),
    )
    mkt.loc[rv_q33.isna(), "realized_vol_regime"] = np.nan

    sma_50 = nifty_close.rolling(50).mean().shift(1)
    sma_200 = nifty_close.rolling(200).mean().shift(1)
    mkt["trend_regime"] = np.where(nifty_close > sma_50, "Uptrend", "Downtrend")
    mkt.loc[sma_50.isna(), "trend_regime"] = np.nan
    mkt["bull_bear_regime"] = np.where(nifty_close > sma_200, "Bull", "Bear")
    mkt.loc[sma_200.isna(), "bull_bear_regime"] = np.nan

    return mkt


def build_pair_features(
    log_prices: pd.DataFrame,
    log_returns: pd.DataFrame,
    sym_a: str,
    sym_b: str,
    sector: str,
    window: int = 60,
    z_entry: float = 2.0,
    z_exit: float = 0.5,
) -> pd.DataFrame:
    """Construct all causal features and logical signals for a single pair."""
    col_a = f"{sym_a}.NS"
    col_b = f"{sym_b}.NS"
    pa = log_prices[col_a]
    pb = log_prices[col_b]
    ra = log_returns[col_a]
    rb = log_returns[col_b]

    df = pd.DataFrame(index=log_prices.index)
    df["pair_id"] = f"{sym_a}_{sym_b}"
    df["sector"] = sector

    # Causal rolling OLS hedge ratio estimated on [t-window, t-1]
    cov_ab = pa.rolling(window).cov(pb).shift(1)
    var_b = pb.rolling(window).var().shift(1)
    df["hedge_ratio"] = cov_ab / var_b
    alpha_t = pa.rolling(window).mean().shift(1) - df["hedge_ratio"] * pb.rolling(window).mean().shift(1)

    # Spread & rolling moments (causal)
    df["spread"] = pa - (alpha_t + df["hedge_ratio"] * pb)
    df["spread_mean"] = df["spread"].rolling(window).mean().shift(1)
    df["spread_std"] = df["spread"].rolling(window).std().shift(1)
    df["z_score"] = (df["spread"] - df["spread_mean"]) / df["spread_std"]

    # Spread percentile within causal rolling window
    df["spread_percentile"] = (
        df["spread"]
        .rolling(window)
        .apply(lambda x: stats.percentileofscore(x[:-1], x[-1]) / 100.0 if len(x) > 1 else np.nan, raw=True)
    )

    # Return & beta stability diagnostics
    df["rolling_vol_a"] = ra.rolling(window).std() * np.sqrt(252)
    df["rolling_vol_b"] = rb.rolling(window).std() * np.sqrt(252)
    df["rolling_corr"] = ra.rolling(window).corr(rb)
    df["rolling_beta_stability"] = df["hedge_ratio"].rolling(window).std()

    # Residual distribution diagnostics
    df["rolling_resid_vol"] = df["spread"].diff().rolling(window).std()
    df["rolling_resid_skew"] = df["spread"].rolling(window).skew()
    df["rolling_resid_kurt"] = df["spread"].rolling(window).kurt()

    # Mean-reversion diagnostics (causal)
    df["ewm_spread_mean"] = df["spread"].ewm(span=window, min_periods=window).mean().shift(1)
    df["ewm_spread_std"] = df["spread"].ewm(span=window, min_periods=window).std().shift(1)
    df["rolling_half_life"] = df["spread"].rolling(window).apply(rolling_halflife_1d, raw=True).shift(1)
    df["rolling_hurst"] = df["spread"].rolling(window).apply(rolling_hurst_1d, raw=True).shift(1)
    df["rolling_vr_10"] = df["spread"].rolling(window).apply(rolling_vr_1d, raw=True).shift(1)

    # Research-only logical trading state indicators (no PnL or trade simulation)
    df["long_entry_signal"] = (df["z_score"] < -z_entry).astype(int)
    df["short_entry_signal"] = (df["z_score"] > z_entry).astype(int)
    df["exit_signal"] = (df["z_score"].abs() <= z_exit).astype(int)

    return df


def run_feature_engineering(data_dir: Path, window: int = 60) -> pd.DataFrame:
    """Build master research dataset and run strict causality/integrity checks."""
    prices = pd.read_csv(data_dir / "equities_adj_close.csv", index_col="Date", parse_dates=True)
    nifty_df = pd.read_csv(data_dir / "nifty50.csv", index_col="Date", parse_dates=True)
    vix_df = pd.read_csv(data_dir / "india_vix.csv", index_col="Date", parse_dates=True)
    selected_df = pd.read_csv(data_dir / "selected_pairs.csv")
    valid_pairs = selected_df[selected_df["statistically_valid"] == True]

    log_prices = np.log(prices)
    log_returns = log_prices.diff()
    mkt_state = build_market_state(nifty_df, vix_df)

    pair_frames: List[pd.DataFrame] = []
    for _, row in valid_pairs.iterrows():
        pf = build_pair_features(
            log_prices, log_returns, row["ticker_a"], row["ticker_b"], row["sector_a"], window=window
        )
        pf = pf.join(mkt_state, how="left")
        pair_frames.append(pf.reset_index())

    master = pd.concat(pair_frames, ignore_index=True)
    master = master.sort_values(["pair_id", "Date"]).reset_index(drop=True)
    master.to_csv(data_dir / "master_research_dataset.csv", index=False)

    # Validation report
    dup_count = int(master.duplicated(subset=["pair_id", "Date"]).sum())
    is_mono = all(
        grp["Date"].is_monotonic_increasing for _, grp in master.groupby("pair_id")
    )
    missing_counts = master.isna().sum().to_dict()

    report = {
        "total_rows": int(len(master)),
        "num_pairs": int(master["pair_id"].nunique()),
        "pairs": sorted(master["pair_id"].unique().tolist()),
        "rolling_window_days": window,
        "duplicated_pair_date_rows": dup_count,
        "chronological_order_valid": bool(is_mono),
        "missing_values_per_column": {k: int(v) for k, v in missing_counts.items()},
    }
    with open(data_dir / "feature_validation_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(
        f"Feature engineering complete: {report['num_pairs']} pairs, "
        f"{report['total_rows']} rows saved to {data_dir / 'master_research_dataset.csv'}."
    )
    return master


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Feature engineering for statistical arbitrage research.")
    parser.add_argument("--data-dir", type=str, default="data", help="Directory containing clean data")
    parser.add_argument("--window", type=int, default=60, help="Rolling window length in trading days")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_feature_engineering(Path(args.data_dir), window=args.window)
