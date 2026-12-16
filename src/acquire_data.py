"""
Data Acquisition Pipeline for Statistical Arbitrage Research in Indian Equities.

Downloads daily adjusted OHLCV data for a fixed universe of liquid NSE stocks,
NIFTY 50 index, India VIX, and constructs/saves sector classifications and a
risk-free rate proxy. Standardizes dates, removes duplicates, validates missing
observations, aligns all datasets on common trading dates, and outputs a clean
data directory ready for empirical research.

No feature engineering, statistical testing, or backtesting is performed here.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import yfinance as yf


# Fixed universe of liquid NSE large-cap stocks grouped by NSE sector.
# Tickers use Yahoo Finance '.NS' suffix.
NSE_UNIVERSE: Dict[str, str] = {
    # Banking & Financial Services
    "HDFCBANK.NS": "Financial Services",
    "ICICIBANK.NS": "Financial Services",
    "SBIN.NS": "Financial Services",
    "KOTAKBANK.NS": "Financial Services",
    "AXISBANK.NS": "Financial Services",
    "INDUSINDBK.NS": "Financial Services",
    "BAJFINANCE.NS": "Financial Services",
    # Information Technology
    "TCS.NS": "IT",
    "INFY.NS": "IT",
    "WIPRO.NS": "IT",
    "HCLTECH.NS": "IT",
    "TECHM.NS": "IT",
    # Pharmaceuticals & Healthcare
    "SUNPHARMA.NS": "Pharma",
    "DRREDDY.NS": "Pharma",
    "CIPLA.NS": "Pharma",
    "DIVISLAB.NS": "Pharma",
    "APOLLOHOSP.NS": "Pharma",
    # Metals & Mining
    "TATASTEEL.NS": "Metals",
    "JSWSTEEL.NS": "Metals",
    "HINDALCO.NS": "Metals",
    "COALINDIA.NS": "Metals",
    # Automobiles
    "MARUTI.NS": "Auto",
    "M&M.NS": "Auto",
    "BAJAJ-AUTO.NS": "Auto",
    "EICHERMOT.NS": "Auto",
    "HEROMOTOCO.NS": "Auto",
    # FMCG
    "HINDUNILVR.NS": "FMCG",
    "ITC.NS": "FMCG",
    "NESTLEIND.NS": "FMCG",
    "BRITANNIA.NS": "FMCG",
    "TATACONSUM.NS": "FMCG",
    # Energy & Oil/Gas
    "RELIANCE.NS": "Energy",
    "ONGC.NS": "Energy",
    "BPCL.NS": "Energy",
    "NTPC.NS": "Energy",
    "POWERGRID.NS": "Energy",
    # Cement & Infrastructure
    "ULTRACEMCO.NS": "Cement & Infra",
    "GRASIM.NS": "Cement & Infra",
    "LT.NS": "Cement & Infra",
    "ADANIPORTS.NS": "Cement & Infra",
}

BENCHMARK_TICKER = "^NSEI"
VIX_TICKER = "^INDIAVIX"
DEFAULT_RF_ANNUAL_RATE = 0.065  # 6.50% annualized Indian 91-day T-Bill proxy


def standardize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize index to timezone-naive YYYY-MM-DD DatetimeIndex, sort, and deduplicate."""
    out = df.copy()
    idx = pd.to_datetime(out.index)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    out.index = idx.normalize()
    out.index.name = "Date"
    out = out[~out.index.duplicated(keep="first")]
    out = out.sort_index()
    return out


def download_single_series(
    ticker: str, start_date: str, end_date: str, auto_adjust: bool = True
) -> pd.DataFrame:
    """Download daily OHLCV data for a single ticker from Yahoo Finance."""
    df = yf.download(
        ticker,
        start=start_date,
        end=end_date,
        auto_adjust=auto_adjust,
        progress=False,
        threads=False,
    )
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return standardize_dataframe(df)


def download_universe(
    tickers: List[str], start_date: str, end_date: str
) -> Tuple[Dict[str, pd.DataFrame], List[str]]:
    """Download adjusted OHLCV data for all tickers in the universe."""
    data: Dict[str, pd.DataFrame] = {}
    failed: List[str] = []
    for ticker in tickers:
        df = download_single_series(ticker, start_date, end_date, auto_adjust=True)
        if df.empty or "Close" not in df.columns:
            failed.append(ticker)
        else:
            data[ticker] = df
    return data, failed


def build_risk_free_proxy(
    common_dates: pd.DatetimeIndex, annual_rate: float = DEFAULT_RF_ANNUAL_RATE
) -> pd.DataFrame:
    """Construct a daily risk-free rate series using a documented constant annualized proxy."""
    daily_rate = (1.0 + annual_rate) ** (1.0 / 252.0) - 1.0
    rf_df = pd.DataFrame(
        {
            "annual_rate": annual_rate,
            "daily_rate": daily_rate,
        },
        index=common_dates,
    )
    rf_df.index.name = "Date"
    return rf_df


def run_pipeline(
    start_date: str,
    end_date: str,
    output_dir: Path,
    max_missing_pct: float = 0.05,
) -> Dict:
    """Execute the end-to-end data acquisition, validation, and alignment pipeline."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ohlcv_dir = output_dir / "ohlcv"
    ohlcv_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading NIFTY 50 ({BENCHMARK_TICKER}) and India VIX ({VIX_TICKER})...")
    nifty_df = download_single_series(BENCHMARK_TICKER, start_date, end_date, auto_adjust=False)
    vix_df = download_single_series(VIX_TICKER, start_date, end_date, auto_adjust=False)

    if nifty_df.empty:
        raise RuntimeError(f"Failed to download benchmark {BENCHMARK_TICKER}.")
    if vix_df.empty:
        raise RuntimeError(f"Failed to download volatility index {VIX_TICKER}.")

    print(f"Downloading {len(NSE_UNIVERSE)} NSE equity tickers...")
    equity_data, failed_tickers = download_universe(list(NSE_UNIVERSE.keys()), start_date, end_date)

    # Establish reference trading calendar from NIFTY 50
    ref_dates = nifty_df.index

    # Validate missing observations per ticker against reference calendar
    missing_report: Dict[str, Dict] = {}
    valid_equities: Dict[str, pd.DataFrame] = {}
    dropped_tickers: List[str] = []

    for ticker, df in equity_data.items():
        aligned = df.reindex(ref_dates)
        n_missing = int(aligned["Close"].isna().sum())
        missing_pct = float(n_missing / len(ref_dates))
        missing_report[ticker] = {
            "sector": NSE_UNIVERSE[ticker],
            "raw_rows": int(len(df)),
            "missing_on_ref_calendar": n_missing,
            "missing_pct": round(missing_pct * 100, 4),
            "kept": missing_pct <= max_missing_pct,
        }
        if missing_pct <= max_missing_pct:
            valid_equities[ticker] = aligned
        else:
            dropped_tickers.append(ticker)

    # Align all datasets on common trading dates (intersection of NIFTY 50 and non-null equity closes)
    close_panel = pd.DataFrame(
        {ticker: df["Close"] for ticker, df in valid_equities.items()},
        index=ref_dates,
    )
    common_dates = close_panel.dropna(how="any").index
    common_dates = common_dates.intersection(nifty_df.dropna(subset=["Close"]).index)

    # Align India VIX to common_dates; forward-fill isolated single-day gaps if any
    vix_aligned = vix_df.reindex(common_dates)
    vix_missing_before_ffill = int(vix_aligned["Close"].isna().sum())
    vix_aligned = vix_aligned.ffill().bfill()

    nifty_aligned = nifty_df.reindex(common_dates)
    close_panel_aligned = close_panel.reindex(common_dates)
    rf_df = build_risk_free_proxy(common_dates, DEFAULT_RF_ANNUAL_RATE)

    # Save cleaned datasets
    close_panel_aligned.to_csv(output_dir / "equities_adj_close.csv")
    nifty_aligned.to_csv(output_dir / "nifty50.csv")
    vix_aligned.to_csv(output_dir / "india_vix.csv")
    rf_df.to_csv(output_dir / "risk_free_rate.csv")

    for ticker, df in valid_equities.items():
        df.reindex(common_dates).to_csv(ohlcv_dir / f"{ticker.replace('.NS', '')}.csv")

    sector_df = pd.DataFrame(
        [
            {"ticker": t, "symbol": t.replace(".NS", ""), "sector": NSE_UNIVERSE[t]}
            for t in valid_equities.keys()
        ]
    ).sort_values(["sector", "symbol"])
    sector_df.to_csv(output_dir / "sector_classification.csv", index=False)

    quality_report = {
        "requested_start_date": start_date,
        "requested_end_date": end_date,
        "actual_start_date": str(common_dates.min().date()),
        "actual_end_date": str(common_dates.max().date()),
        "reference_calendar_days": int(len(ref_dates)),
        "common_aligned_days": int(len(common_dates)),
        "total_universe_tickers": len(NSE_UNIVERSE),
        "failed_downloads": failed_tickers,
        "dropped_for_missing_data": dropped_tickers,
        "retained_tickers_count": len(valid_equities),
        "vix_missing_before_ffill": vix_missing_before_ffill,
        "max_missing_pct_threshold": max_missing_pct * 100,
        "risk_free_proxy_annual_rate": DEFAULT_RF_ANNUAL_RATE,
        "per_ticker_missing_report": missing_report,
    }

    with open(output_dir / "data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2)

    print(
        f"Pipeline complete: {len(valid_equities)}/{len(NSE_UNIVERSE)} tickers retained, "
        f"{len(common_dates)} common trading days ({quality_report['actual_start_date']} to "
        f"{quality_report['actual_end_date']})."
    )
    return quality_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Acquire and validate Indian equity data for statistical arbitrage research."
    )
    parser.add_argument("--start-date", type=str, default="2015-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", type=str, default="2025-12-31", help="End date (YYYY-MM-DD)")
    parser.add_argument("--output-dir", type=str, default="data", help="Output directory for clean data")
    parser.add_argument(
        "--max-missing-pct",
        type=float,
        default=0.05,
        help="Maximum allowed fraction of missing trading days per ticker (default: 0.05)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(
        start_date=args.start_date,
        end_date=args.end_date,
        output_dir=Path(args.output_dir),
        max_missing_pct=args.max_missing_pct,
    )
