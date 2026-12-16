# Data Documentation: Statistical Arbitrage Research in Indian Equities

---

## 1. Data Sources

All market data is acquired programmatically via `acquire_data.py` from publicly available Yahoo Finance endpoints (`yfinance`):

| Dataset | Source / Ticker | Description |
| :--- | :--- | :--- |
| **NSE Equity Universe (40 Stocks)** | Yahoo Finance (`.NS` suffix) | Daily adjusted OHLCV (`auto_adjust=True`) for 40 liquid NIFTY 50 / large-cap NSE equities across 8 sectors. |
| **NIFTY 50 Index** | Yahoo Finance (`^NSEI`) | Daily unadjusted index OHLCV serving as the market benchmark and reference NSE trading calendar. |
| **India VIX** | Yahoo Finance (`^INDIAVIX`) | Daily implied volatility index for the NIFTY 50, used for volatility regime conditioning. |
| **Risk-Free Rate Proxy** | Constructed (`6.50%` p.a.) | Constant annualized 91-day Indian T-Bill proxy (`0.065`), converted to a daily rate via $(1 + 0.065)^{1/252} - 1$. |
| **Sector Classification** | NSE Industry Mapping | Canonical mapping of each `.NS` ticker to one of 8 NSE sectors: Financial Services (7), IT (5), Pharma (5), Metals (4), Auto (5), FMCG (5), Energy (5), Cement & Infra (4). |

---

## 2. Date Ranges

- **Requested Window:** `2015-01-01` to `2025-12-31` (configurable via `--start-date` and `--end-date` CLI flags).
- **Actual Aligned Window:** `2015-01-02` to `2025-12-30`.
- **Total Common Trading Days:** `2,707` trading days.

---

## 3. Output Directory & Variable Descriptions

The pipeline outputs a clean `data/` directory:

- `data/equities_adj_close.csv`: Wide panel (`2707 x 40`) of split- and dividend-adjusted daily closing prices (`Close`), indexed by `Date` (`YYYY-MM-DD`).
- `data/ohlcv/<SYMBOL>.csv`: Per-stock daily adjusted `Open`, `High`, `Low`, `Close`, and `Volume` aligned to the common trading calendar.
- `data/nifty50.csv`: Daily `Open`, `High`, `Low`, `Close`, `Adj Close`, and `Volume` for `^NSEI`.
- `data/india_vix.csv`: Daily `Open`, `High`, `Low`, `Close`, `Adj Close`, and `Volume` for `^INDIAVIX`.
- `data/risk_free_rate.csv`: Daily `annual_rate` (`0.065`) and `daily_rate` (`~0.0002499`).
- `data/sector_classification.csv`: Mapping of `ticker`, `symbol`, and `sector` for all retained equities.
- `data/data_quality_report.json`: Machine-readable audit log of download status, missingness, and alignment counts.

---

## 4. Quality Checks

The following automated checks are enforced in `acquire_data.py`:

1. **Date Standardization:** All indices are converted to timezone-naive `YYYY-MM-DD` `DatetimeIndex` values and sorted in ascending chronological order.
2. **Deduplication:** Duplicate date entries are removed (`keep="first"`).
3. **Reference Calendar Alignment:** All equity series are reindexed against the NIFTY 50 (`^NSEI`) trading calendar (`2,707` days).
4. **Missingness Threshold:** Tickers with $> 5.0\%$ missing observations on the reference calendar are automatically dropped.
5. **Common-Date Intersection:** All datasets are aligned on the exact intersection of non-null equity closes and NIFTY 50 trading dates.

---

## 5. Missing Data Report

From the executed run (`2015-01-01` to `2025-12-31`):

- **Total Universe Tickers:** 40
- **Failed Downloads:** 0 (`[]`)
- **Dropped for Missing Data ($>5\%$):** 0 (`[]`)
- **Retained Tickers:** 40 / 40 (`100%`)
- **Equity Missingness on Reference Calendar:** `0.0%` across all 40 retained tickers.
- **India VIX Missingness:** `16` missing observations on the common trading calendar (`0.59%`), resolved via forward-fill (`ffill`) followed by backward-fill (`bfill`) for any leading gap.

---

## 6. Assumptions

1. **Adjusted Prices:** `auto_adjust=True` in `yfinance` accurately accounts for all corporate actions (splits, bonus issues, dividends) over 2015–2025.
2. **Risk-Free Rate Proxy:** Because a clean, free, programmatic daily series for Indian 91-day T-Bills is not available via Yahoo Finance, a constant `6.50%` annualized rate is used as a transparent proxy.
3. **VIX Forward-Fill:** Isolated missing values in `^INDIAVIX` (16 days out of 2,707) are assumed to carry the prior trading day's implied volatility.

---

## 7. Known Limitations

- **Survivorship Bias:** The universe consists of 40 currently prominent, liquid NSE large-cap stocks. Stocks that were delisted, merged, or dropped from the NIFTY 50 during 2015–2025 are not included.
- **Static Risk-Free Rate:** A constant 6.50% proxy does not capture RBI rate-hike/cut cycles (e.g., 2020–2021 easing vs. 2022–2023 tightening), though its impact on market-neutral spread returns is minimal.
- **Daily Frequency:** Daily closing prices do not capture intraday liquidity, bid-ask spreads, or execution slippage.
