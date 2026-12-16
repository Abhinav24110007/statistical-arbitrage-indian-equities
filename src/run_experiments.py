"""
Empirical Backtesting & Research Experiments Module.

Implements a strictly causal walk-forward pairs-trading backtest and executes
Experiments 1-6 on the 6 statistically valid Indian equity pairs, computing
performance metrics, statistical tests, effect sizes, bootstrap 95% CIs,
and publication-quality figures.
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

sns.set_theme(style="whitegrid", context="paper", font_scale=1.15)


def compute_metrics(
    net_ret: pd.Series,
    rf_daily: pd.Series,
    pos: pd.Series,
) -> Dict:
    """Compute comprehensive performance, risk, and trade-level metrics."""
    r = net_ret.dropna()
    rf = rf_daily.reindex(r.index).fillna(0.0)
    excess = r - rf

    n_days = len(r)
    if n_days == 0 or r.std() == 0:
        return {k: 0.0 for k in [
            "cagr", "ann_return", "ann_vol", "sharpe", "sortino", "calmar",
            "max_drawdown", "win_rate", "profit_factor", "avg_trade",
            "avg_holding_days", "num_trades", "t_stat", "p_value", "cohens_d",
            "sharpe_ci_low", "sharpe_ci_high"
        ]}

    cum = (1.0 + r).cumprod()
    total_ret = cum.iloc[-1] - 1.0
    years = n_days / 252.0
    cagr = float((1.0 + total_ret) ** (1.0 / years) - 1.0) if (1.0 + total_ret) > 0 else -1.0
    ann_ret = float(r.mean() * 252.0)
    ann_vol = float(r.std() * np.sqrt(252.0))

    sharpe = float((excess.mean() / excess.std()) * np.sqrt(252.0)) if excess.std() > 0 else 0.0
    downside = excess[excess < 0]
    downside_std = float(np.sqrt((downside ** 2).mean())) if len(downside) > 0 else 0.0
    sortino = float((excess.mean() / downside_std) * np.sqrt(252.0)) if downside_std > 0 else 0.0

    peak = cum.cummax()
    dd = (cum - peak) / peak
    max_dd = float(dd.min())
    calmar = float(cagr / abs(max_dd)) if max_dd < 0 else 0.0

    # Trade-level accounting
    p = pos.reindex(r.index).fillna(0.0)
    trade_id = (p != p.shift(1)).cumsum()
    active_trades = r.groupby(trade_id).apply(lambda x: (1.0 + x).prod() - 1.0)
    active_pos = p.groupby(trade_id).first()
    active_len = p.groupby(trade_id).size()
    closed_mask = active_pos != 0
    trade_rets = active_trades[closed_mask]
    trade_lens = active_len[closed_mask]

    num_trades = int(len(trade_rets))
    if num_trades > 0:
        win_rate = float((trade_rets > 0).mean())
        gains = trade_rets[trade_rets > 0].sum()
        losses = abs(trade_rets[trade_rets < 0].sum())
        profit_factor = float(gains / losses) if losses > 0 else np.inf
        avg_trade = float(trade_rets.mean())
        avg_hold = float(trade_lens.mean())
    else:
        win_rate = profit_factor = avg_trade = avg_hold = 0.0

    # Statistical significance & effect size
    t_stat, p_val = stats.ttest_1samp(excess.values, 0.0)
    cohens_d = float(excess.mean() / excess.std()) if excess.std() > 0 else 0.0

    # Bootstrap 95% CI for Sharpe ratio
    rng = np.random.default_rng(42)
    ex_vals = excess.values
    boot_sharpes = []
    for _ in range(500):
        sample = rng.choice(ex_vals, size=len(ex_vals), replace=True)
        s_std = sample.std()
        if s_std > 0:
            boot_sharpes.append((sample.mean() / s_std) * np.sqrt(252.0))
    ci_low, ci_high = (
        (float(np.percentile(boot_sharpes, 2.5)), float(np.percentile(boot_sharpes, 97.5)))
        if boot_sharpes
        else (0.0, 0.0)
    )

    return {
        "cagr": round(cagr * 100, 2),
        "ann_return": round(ann_ret * 100, 2),
        "ann_vol": round(ann_vol * 100, 2),
        "sharpe": round(sharpe, 3),
        "sortino": round(sortino, 3),
        "calmar": round(calmar, 3),
        "max_drawdown": round(max_dd * 100, 2),
        "win_rate": round(win_rate * 100, 2),
        "profit_factor": round(profit_factor, 2) if np.isfinite(profit_factor) else 999.0,
        "avg_trade": round(avg_trade * 100, 3),
        "avg_holding_days": round(avg_hold, 1),
        "num_trades": num_trades,
        "t_stat": round(float(t_stat), 3),
        "p_value": round(float(p_val), 4),
        "cohens_d": round(cohens_d, 4),
        "sharpe_ci_low": round(ci_low, 3),
        "sharpe_ci_high": round(ci_high, 3),
    }


def backtest_pair(
    log_prices: pd.DataFrame,
    sym_a: str,
    sym_b: str,
    window: int = 60,
    z_entry: float = 2.0,
    z_exit: float = 0.5,
    commission_bps: float = 10.0,
    slippage_bps: float = 5.0,
    exec_delay: int = 1,
    borrow_rate_annual: float = 0.02,
    position_size: float = 1.0,
) -> Tuple[pd.Series, pd.Series]:
    """Strictly causal walk-forward backtest for a single pair."""
    pa = log_prices[f"{sym_a}.NS"]
    pb = log_prices[f"{sym_b}.NS"]
    ra = pa.diff()
    rb = pb.diff()

    # Causal rolling OLS hedge ratio
    cov_ab = pa.rolling(window).cov(pb).shift(1)
    var_b = pb.rolling(window).var().shift(1)
    beta = (cov_ab / var_b).clip(-5.0, 5.0)
    alpha = pa.rolling(window).mean().shift(1) - beta * pb.rolling(window).mean().shift(1)

    spread = pa - (alpha + beta * pb)
    s_mean = spread.rolling(window).mean().shift(1)
    s_std = spread.rolling(window).std().shift(1)
    z = (spread - s_mean) / s_std

    # Generate causal signal state q_t in {-1, 0, +1}
    q = np.zeros(len(z))
    z_vals = z.values
    curr = 0.0
    for i in range(len(z_vals)):
        zv = z_vals[i]
        if np.isnan(zv):
            curr = 0.0
        elif curr == 0.0:
            if zv < -z_entry:
                curr = 1.0
            elif zv > z_entry:
                curr = -1.0
        else:
            if abs(zv) <= z_exit:
                curr = 0.0
        q[i] = curr

    q_series = pd.Series(q, index=z.index)
    pos = q_series.shift(exec_delay).fillna(0.0) * position_size

    # Beta-normalized gross return
    denom = 1.0 + beta.abs()
    gross_ret = pos.shift(1).fillna(0.0) * (ra - beta.shift(1) * rb) / denom.shift(1)
    gross_ret = gross_ret.fillna(0.0)

    # Transaction & borrow costs
    turnover = pos.diff().abs().fillna(0.0)
    tx_cost = turnover * ((commission_bps + slippage_bps) * 1e-4)
    borrow_cost = pos.shift(1).abs().fillna(0.0) * (borrow_rate_annual / 252.0)

    net_ret = gross_ret - tx_cost - borrow_cost
    return net_ret, pos


def run_all_experiments(data_dir: Path, fig_dir: Path) -> Dict:
    fig_dir.mkdir(parents=True, exist_ok=True)
    prices = pd.read_csv(data_dir / "equities_adj_close.csv", index_col="Date", parse_dates=True)
    rf_df = pd.read_csv(data_dir / "risk_free_rate.csv", index_col="Date", parse_dates=True)
    master = pd.read_csv(data_dir / "master_research_dataset.csv", parse_dates=["Date"])
    selected = pd.read_csv(data_dir / "selected_pairs.csv")
    valid_pairs = selected[selected["statistically_valid"] == True]

    log_prices = np.log(prices)
    rf_daily = rf_df["daily_rate"]
    pairs = [(r["ticker_a"], r["ticker_b"]) for _, r in valid_pairs.iterrows()]

    # --- Experiment 1: Baseline Mean-Reversion Profitability ---
    exp1_rows = []
    pair_rets = {}
    for a, b in pairs:
        ret, pos = backtest_pair(log_prices, a, b)
        pair_rets[f"{a}_{b}"] = ret
        m = compute_metrics(ret, rf_daily, pos)
        m["pair"] = f"{a}_{b}"
        exp1_rows.append(m)

    port_ret = pd.DataFrame(pair_rets).mean(axis=1)
    port_pos = pd.Series(1.0, index=port_ret.index)
    port_m = compute_metrics(port_ret, rf_daily, port_pos)
    port_m["pair"] = "EQUAL_WEIGHT_PORTFOLIO"
    exp1_rows.append(port_m)
    exp1_df = pd.DataFrame(exp1_rows)
    exp1_df.to_csv(data_dir / "exp1_pair_profitability.csv", index=False)

    # Figure 1: Cumulative Returns
    plt.figure(figsize=(10, 5.5))
    for name, r in pair_rets.items():
        plt.plot((1 + r).cumprod(), alpha=0.65, linewidth=1.2, label=name)
    plt.plot((1 + port_ret).cumprod(), color="black", linewidth=2.4, label="Equal-Weight Portfolio")
    plt.title("Experiment 1: Cumulative Net Equity Curves (Baseline Walk-Forward)")
    plt.ylabel("Growth of ₹1")
    plt.legend(loc="upper left", fontsize=8, ncol=2)
    plt.tight_layout()
    plt.savefig(fig_dir / "fig1_cumulative_returns.png", dpi=200)
    plt.close()

    # --- Experiment 2: Threshold Sensitivity ---
    exp2_rows = []
    for ze in [1.0, 1.5, 2.0, 2.5, 3.0]:
        for zx in [0.0, 0.25, 0.5, 0.75]:
            rets = [backtest_pair(log_prices, a, b, z_entry=ze, z_exit=zx)[0] for a, b in pairs]
            pr = pd.DataFrame(rets).T.mean(axis=1)
            m = compute_metrics(pr, rf_daily, pd.Series(1.0, index=pr.index))
            exp2_rows.append({"z_entry": ze, "z_exit": zx, "sharpe": m["sharpe"], "cagr": m["cagr"], "max_dd": m["max_drawdown"]})
    exp2_df = pd.DataFrame(exp2_rows)
    exp2_df.to_csv(data_dir / "exp2_threshold_sensitivity.csv", index=False)

    piv = exp2_df.pivot(index="z_entry", columns="z_exit", values="sharpe")
    plt.figure(figsize=(7, 5))
    sns.heatmap(piv, annot=True, fmt=".2f", cmap="RdYlGn", center=0)
    plt.title("Experiment 2: Portfolio Sharpe Ratio Across Entry/Exit Z-Score Thresholds")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig2_threshold_heatmap.png", dpi=200)
    plt.close()

    # --- Experiment 3: Rolling-Window Sensitivity ---
    exp3_rows = []
    for w in [20, 40, 60, 90, 120, 252]:
        rets = [backtest_pair(log_prices, a, b, window=w)[0] for a, b in pairs]
        pr = pd.DataFrame(rets).T.mean(axis=1)
        m = compute_metrics(pr, rf_daily, pd.Series(1.0, index=pr.index))
        exp3_rows.append({"window": w, "sharpe": m["sharpe"], "cagr": m["cagr"], "max_dd": m["max_drawdown"], "ann_vol": m["ann_vol"]})
    exp3_df = pd.DataFrame(exp3_rows)
    exp3_df.to_csv(data_dir / "exp3_window_sensitivity.csv", index=False)

    plt.figure(figsize=(8, 4.5))
    plt.plot(exp3_df["window"], exp3_df["sharpe"], marker="o", linewidth=2)
    plt.title("Experiment 3: Portfolio Sharpe Ratio vs. Rolling Estimation Window")
    plt.xlabel("Rolling Window (Trading Days)")
    plt.ylabel("Net Sharpe Ratio")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig3_window_sensitivity.png", dpi=200)
    plt.close()

    # --- Experiment 4: Market-Regime Analysis ---
    mkt = master[master["pair_id"] == master["pair_id"].iloc[0]].set_index("Date")[
        ["vix_regime", "bull_bear_regime", "realized_vol_regime"]
    ]
    exp4_rows = []
    for col in ["vix_regime", "bull_bear_regime", "realized_vol_regime"]:
        for val, grp in mkt.groupby(col):
            sub_r = port_ret.reindex(grp.index).dropna()
            m = compute_metrics(sub_r, rf_daily, pd.Series(1.0, index=sub_r.index))
            exp4_rows.append({"regime_type": col, "regime": val, "days": len(sub_r), "sharpe": m["sharpe"], "ann_return": m["ann_return"], "ann_vol": m["ann_vol"]})
    exp4_df = pd.DataFrame(exp4_rows)
    exp4_df.to_csv(data_dir / "exp4_regime_analysis.csv", index=False)

    plt.figure(figsize=(8.5, 4.5))
    sns.barplot(data=exp4_df, x="regime", y="sharpe", hue="regime_type")
    plt.axhline(0, color="black", linewidth=0.8, linestyle="--")
    plt.title("Experiment 4: Portfolio Sharpe Ratio by Market Regime")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig4_regime_performance.png", dpi=200)
    plt.close()

    # --- Experiment 5: Transaction-Cost Stress Testing ---
    exp5_rows = []
    for comm in [0.0, 5.0, 10.0, 15.0, 20.0, 30.0]:
        rets = [backtest_pair(log_prices, a, b, commission_bps=comm, slippage_bps=5.0)[0] for a, b in pairs]
        pr = pd.DataFrame(rets).T.mean(axis=1)
        m = compute_metrics(pr, rf_daily, pd.Series(1.0, index=pr.index))
        exp5_rows.append({"test": "commission_bps", "value": comm, "sharpe": m["sharpe"], "cagr": m["cagr"]})
    for delay in [0, 1, 2]:
        rets = [backtest_pair(log_prices, a, b, exec_delay=delay)[0] for a, b in pairs]
        pr = pd.DataFrame(rets).T.mean(axis=1)
        m = compute_metrics(pr, rf_daily, pd.Series(1.0, index=pr.index))
        exp5_rows.append({"test": "exec_delay_days", "value": delay, "sharpe": m["sharpe"], "cagr": m["cagr"]})
    exp5_df = pd.DataFrame(exp5_rows)
    exp5_df.to_csv(data_dir / "exp5_cost_stress_test.csv", index=False)

    comm_sub = exp5_df[exp5_df["test"] == "commission_bps"]
    plt.figure(figsize=(8, 4.5))
    plt.plot(comm_sub["value"], comm_sub["sharpe"], marker="s", color="crimson", linewidth=2)
    plt.axhline(0, color="black", linestyle="--", linewidth=0.8)
    plt.title("Experiment 5: Net Sharpe Ratio vs. One-Way Commission (bps)")
    plt.xlabel("One-Way Commission (bps)")
    plt.ylabel("Net Sharpe Ratio")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig5_cost_stress_test.png", dpi=200)
    plt.close()

    # --- Experiment 6: In-Sample vs Out-of-Sample Evaluation ---
    split_date = "2021-01-01"
    exp6_rows = []
    for label, mask in [("In-Sample (2015-2020)", port_ret.index < split_date), ("Out-of-Sample (2021-2025)", port_ret.index >= split_date)]:
        sub_r = port_ret[mask]
        m = compute_metrics(sub_r, rf_daily, pd.Series(1.0, index=sub_r.index))
        m["period"] = label
        exp6_rows.append(m)
    exp6_df = pd.DataFrame(exp6_rows)
    exp6_df.to_csv(data_dir / "exp6_is_vs_oos.csv", index=False)

    plt.figure(figsize=(6.5, 4.5))
    sns.barplot(data=exp6_df, x="period", y="sharpe", palette="Blues_d")
    plt.axhline(0, color="black", linestyle="--", linewidth=0.8)
    plt.title("Experiment 6: In-Sample vs. Out-of-Sample Portfolio Sharpe Ratio")
    plt.tight_layout()
    plt.savefig(fig_dir / "fig6_is_vs_oos.png", dpi=200)
    plt.close()

    print("All 6 experiments and 6 figures completed successfully.")
    return {"exp1": exp1_df, "exp2": exp2_df, "exp3": exp3_df, "exp4": exp4_df, "exp5": exp5_df, "exp6": exp6_df}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run empirical backtesting and research experiments.")
    parser.add_argument("--data-dir", type=str, default="data")
    parser.add_argument("--fig-dir", type=str, default="figures")
    args = parser.parse_args()
    run_all_experiments(Path(args.data_dir), Path(args.fig_dir))
