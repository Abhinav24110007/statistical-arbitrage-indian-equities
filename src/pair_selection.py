"""
Pair Selection & Statistical Foundation Module for Indian Equities.

Computes log prices/returns, generates intra-sector (and optional cross-sector)
candidate pairs, runs cointegration (Engle-Granger, Johansen), stationarity
(ADF, KPSS), mean-reversion (Hurst exponent, Lo-MacKinlay Variance Ratio,
Ornstein-Uhlenbeck half-life), and split-sample stability diagnostics, and
ranks pairs using a transparent composite score.

No trading signals, z-scores, or backtesting are performed here.
"""

import argparse
import warnings
from itertools import combinations
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.stattools import adfuller, coint, kpss
from statsmodels.tsa.vector_ar.vecm import coint_johansen

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)


def compute_hurst_exponent(series: np.ndarray, max_lag: int = 20) -> float:
    """Estimate Hurst exponent via variance of lagged differences: Var(S_{t+tau} - S_t) ~ tau^{2H}."""
    lags = np.arange(2, max_lag + 1)
    tau = [np.std(series[lag:] - series[:-lag]) for lag in lags]
    valid = [(l, t) for l, t in zip(lags, tau) if t > 0]
    if len(valid) < 3:
        return np.nan
    x = np.log([v[0] for v in valid])
    y = np.log([v[1] for v in valid])
    slope, _, _, _, _ = stats.linregress(x, y)
    return float(slope)


def compute_variance_ratio(series: np.ndarray, q: int = 10) -> Tuple[float, float]:
    """
    Compute Lo-MacKinlay Variance Ratio VR(q) and heteroskedasticity-consistent z-stat
    on the spread levels: VR(q) = Var(S_{t+q} - S_t) / (q * Var(S_{t+1} - S_t)).
    VR(q) < 1 indicates mean reversion.
    """
    diffs_1 = np.diff(series)
    n = len(diffs_1)
    if n <= q + 2:
        return np.nan, np.nan
    var_1 = np.var(diffs_1, ddof=1)
    if var_1 == 0:
        return np.nan, np.nan
    diffs_q = series[q:] - series[:-q]
    var_q = np.var(diffs_q, ddof=1)
    vr = float(var_q / (q * var_1))

    # Asymptotic variance under heteroskedasticity
    mu = np.mean(diffs_1)
    sq_dev = (diffs_1 - mu) ** 2
    denom = (np.sum(sq_dev)) ** 2
    if denom == 0:
        return vr, np.nan
    delta_sum = 0.0
    for k in range(1, q):
        weight = (2.0 * (q - k) / q) ** 2
        cov_k = np.sum(sq_dev[k:] * sq_dev[:-k])
        delta_k = n * cov_k / denom
        delta_sum += weight * delta_k
    z_stat = float((vr - 1.0) / np.sqrt(delta_sum)) if delta_sum > 0 else np.nan
    return vr, z_stat


def estimate_ou_halflife(spread: np.ndarray) -> float:
    """Estimate Ornstein-Uhlenbeck half-life (in trading days) from delta_S_t = c + theta * S_{t-1} + eps."""
    s_lag = spread[:-1]
    delta_s = np.diff(spread)
    slope, _, _, _, _ = stats.linregress(s_lag, delta_s)
    if slope >= 0 or (1.0 + slope) <= 0:
        return np.inf
    return float(-np.log(2.0) / np.log(1.0 + slope))


def analyze_pair(
    log_prices: pd.DataFrame,
    log_returns: pd.DataFrame,
    ticker_a: str,
    ticker_b: str,
    sector_a: str,
    sector_b: str,
) -> Dict:
    """Run full statistical battery on a single candidate pair (A, B)."""
    pa = log_prices[ticker_a].values
    pb = log_prices[ticker_b].values
    ra = log_returns[ticker_a].values
    rb = log_returns[ticker_b].values

    # Correlations on daily log returns
    pearson_corr, _ = stats.pearsonr(ra, rb)
    spearman_corr, _ = stats.spearmanr(ra, rb)

    # OLS hedge ratio: p_A = alpha + beta * p_B + spread
    beta, alpha, _, _, _ = stats.linregress(pb, pa)
    spread = pa - (alpha + beta * pb)

    # Engle-Granger cointegration test
    eg_stat, eg_pval, _ = coint(pa, pb)

    # Johansen cointegration test (trace & max-eigenvalue at r=0)
    joh = coint_johansen(np.column_stack([pa, pb]), det_order=0, k_ar_diff=1)
    joh_trace_stat = float(joh.lr1[0])
    joh_trace_crit95 = float(joh.cvt[0, 1])
    joh_maxeig_stat = float(joh.lr2[0])
    joh_maxeig_crit95 = float(joh.cvm[0, 1])

    # Spread stationarity: ADF & KPSS
    adf_res = adfuller(spread, autolag="AIC")
    adf_stat, adf_pval = float(adf_res[0]), float(adf_res[1])

    kpss_stat, kpss_pval, _, _ = kpss(spread, regression="c", nlags="auto")

    # Mean-reversion diagnostics
    hurst = compute_hurst_exponent(spread, max_lag=20)
    vr_10, vr_10_z = compute_variance_ratio(spread, q=10)
    half_life = estimate_ou_halflife(spread)

    # Split-sample stability (first half vs second half Engle-Granger p-value)
    mid = len(pa) // 2
    _, eg_pval_h1, _ = coint(pa[:mid], pb[:mid])
    _, eg_pval_h2, _ = coint(pa[mid:], pb[mid:])

    return {
        "ticker_a": ticker_a.replace(".NS", ""),
        "ticker_b": ticker_b.replace(".NS", ""),
        "sector_a": sector_a,
        "sector_b": sector_b,
        "intra_sector": sector_a == sector_b,
        "pearson_corr": round(float(pearson_corr), 4),
        "spearman_corr": round(float(spearman_corr), 4),
        "ols_alpha": round(float(alpha), 4),
        "ols_beta": round(float(beta), 4),
        "eg_stat": round(float(eg_stat), 4),
        "eg_pvalue": round(float(eg_pval), 6),
        "joh_trace_stat": round(joh_trace_stat, 4),
        "joh_trace_crit95": round(joh_trace_crit95, 4),
        "joh_trace_pass": joh_trace_stat > joh_trace_crit95,
        "joh_maxeig_stat": round(joh_maxeig_stat, 4),
        "joh_maxeig_crit95": round(joh_maxeig_crit95, 4),
        "adf_stat": round(adf_stat, 4),
        "adf_pvalue": round(adf_pval, 6),
        "kpss_stat": round(float(kpss_stat), 4),
        "kpss_pvalue": round(float(kpss_pval), 4),
        "hurst_exponent": round(hurst, 4),
        "vr_10": round(vr_10, 4),
        "vr_10_z": round(vr_10_z, 4),
        "half_life_days": round(half_life, 2) if np.isfinite(half_life) else np.inf,
        "eg_pvalue_h1": round(float(eg_pval_h1), 6),
        "eg_pvalue_h2": round(float(eg_pval_h2), 6),
    }


def score_and_rank_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transparent composite scoring in [0, 100]:
      - Cointegration Strength (35%): 1 - eg_pvalue, plus Johansen trace pass bonus
      - Stationarity (25%): (1 - adf_pvalue), KPSS pass (p > 0.05), Hurst < 0.5
      - Mean-Reversion Speed (20%): exp(-half_life / 20) for finite half-life
      - Split-Sample Stability (20%): average of (1 - eg_pvalue_h1) and (1 - eg_pvalue_h2)
    """
    out = df.copy()

    coint_score = 0.7 * (1.0 - out["eg_pvalue"].clip(0, 1)) + 0.3 * out["joh_trace_pass"].astype(float)
    kpss_pass = (out["kpss_pvalue"] > 0.05).astype(float)
    hurst_score = ((0.5 - out["hurst_exponent"].clip(0, 0.5)) / 0.5).fillna(0.0)
    stat_score = 0.4 * (1.0 - out["adf_pvalue"].clip(0, 1)) + 0.3 * kpss_pass + 0.3 * hurst_score

    hl = out["half_life_days"].replace(np.inf, 1e6)
    speed_score = np.where((hl > 1.0) & (hl <= 120.0), np.exp(-hl / 25.0), 0.0)

    stab_score = 0.5 * (1.0 - out["eg_pvalue_h1"].clip(0, 1)) + 0.5 * (1.0 - out["eg_pvalue_h2"].clip(0, 1))

    out["composite_score"] = (
        100.0 * (0.35 * coint_score + 0.25 * stat_score + 0.20 * speed_score + 0.20 * stab_score)
    ).round(2)

    out["statistically_valid"] = (
        (out["eg_pvalue"] < 0.10)
        & (out["adf_pvalue"] < 0.10)
        & (out["half_life_days"] > 1.0)
        & (out["half_life_days"] <= 60.0)
        & (out["hurst_exponent"] < 0.50)
    )

    return out.sort_values(["statistically_valid", "composite_score"], ascending=[False, False]).reset_index(drop=True)


def run_pair_selection(
    data_dir: Path,
    include_cross_sector: bool = False,
    top_n: int = 10,
) -> pd.DataFrame:
    """Load clean price data, evaluate candidate pairs, and save ranked results."""
    prices = pd.read_csv(data_dir / "equities_adj_close.csv", index_col="Date", parse_dates=True)
    sectors_df = pd.read_csv(data_dir / "sector_classification.csv")
    sector_map = dict(zip(sectors_df["ticker"], sectors_df["sector"]))

    log_prices = np.log(prices)
    log_returns = log_prices.diff().dropna()

    tickers = list(prices.columns)
    candidate_pairs: List[Tuple[str, str]] = []
    for a, b in combinations(tickers, 2):
        if include_cross_sector or (sector_map[a] == sector_map[b]):
            candidate_pairs.append((a, b))

    print(f"Evaluating {len(candidate_pairs)} candidate pairs...")
    results = [
        analyze_pair(log_prices, log_returns, a, b, sector_map[a], sector_map[b])
        for a, b in candidate_pairs
    ]

    ranked = score_and_rank_pairs(pd.DataFrame(results))
    ranked.to_csv(data_dir / "pair_selection_results.csv", index=False)

    selected = ranked[ranked["statistically_valid"]].head(top_n)
    if len(selected) < top_n:
        selected = ranked.head(top_n)
    selected.to_csv(data_dir / "selected_pairs.csv", index=False)

    print(
        f"Pair selection complete: {int(ranked['statistically_valid'].sum())}/{len(ranked)} "
        f"pairs passed validity filters. Top {len(selected)} saved to {data_dir / 'selected_pairs.csv'}."
    )
    return ranked


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Statistical pair selection for Indian equities.")
    parser.add_argument("--data-dir", type=str, default="data", help="Directory containing clean data")
    parser.add_argument(
        "--include-cross-sector",
        action="store_true",
        help="Include cross-sector pairs in addition to intra-sector pairs",
    )
    parser.add_argument("--top-n", type=int, default=10, help="Number of top pairs to select")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pair_selection(
        data_dir=Path(args.data_dir),
        include_cross_sector=args.include_cross_sector,
        top_n=args.top_n,
    )
