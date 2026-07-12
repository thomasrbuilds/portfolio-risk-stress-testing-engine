"""Public portfolio risk and stress-testing engine.

The bundled dataset is month-end adjusted-price history. Replace it with a clean
CSV containing Date plus one column per asset, or use --download with yfinance.
All analytics are historical or illustrative; they are not forecasts or advice.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from statistics import NormalDist

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


ASSETS = ["BTC", "MSTR", "SPY", "QQQ", "GLD", "IEF", "CASH"]
WEIGHTS = pd.Series([0.15, 0.10, 0.25, 0.20, 0.10, 0.10, 0.10], index=ASSETS, name="Weight")
BENCHMARK = "SPY"
START_VALUE = 100_000.0
RISK_FREE_ANNUAL = 0.03
CONFIDENCE = 0.95
MONTE_CARLO_SIMS = 10_000
MONTE_CARLO_MONTHS = 60
RANDOM_SEED = 42


def infer_periods(index: pd.DatetimeIndex) -> int:
    median_days = np.median(np.diff(index.values).astype("timedelta64[D]").astype(float))
    return 252 if median_days <= 7 else 12


def load_prices(path: Path) -> pd.DataFrame:
    prices = pd.read_csv(path, parse_dates=["Date"]).set_index("Date").sort_index()
    missing = [asset for asset in ASSETS if asset not in prices.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    return prices[ASSETS].apply(pd.to_numeric, errors="coerce").ffill().dropna()


def download_prices(start: str, end: str) -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to use --download") from exc
    tickers = {"BTC": "BTC-USD", "MSTR": "MSTR", "SPY": "SPY", "QQQ": "QQQ", "GLD": "GLD", "IEF": "IEF", "CASH": "BIL"}
    raw = yf.download(list(tickers.values()), start=start, end=end, auto_adjust=True, progress=False)["Close"]
    raw = raw.rename(columns={ticker: label for label, ticker in tickers.items()})
    return raw[ASSETS].ffill().dropna()


def drawdown(series: pd.Series) -> pd.Series:
    return series / series.cummax() - 1.0


def portfolio_paths(returns: pd.DataFrame, weights: pd.Series) -> pd.DataFrame:
    monthly_rebalanced = (returns @ weights).rename("Monthly rebalanced")
    holdings = weights * START_VALUE
    buy_hold_values = []
    annual_values = []
    annual_holdings = weights * START_VALUE
    last_year = returns.index[0].year
    for date, row in returns.iterrows():
        holdings *= 1 + row
        buy_hold_values.append(holdings.sum())
        annual_holdings *= 1 + row
        if date.year != last_year:
            annual_holdings = annual_holdings.sum() * weights
            last_year = date.year
        annual_values.append(annual_holdings.sum())
    paths = pd.DataFrame(index=returns.index)
    paths["Monthly rebalanced"] = START_VALUE * (1 + monthly_rebalanced).cumprod()
    paths["Annual rebalanced"] = annual_values
    paths["Buy and hold"] = buy_hold_values
    return paths


def compute_metrics(returns: pd.DataFrame, weights: pd.Series, periods: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series]:
    portfolio = (returns @ weights).rename("Portfolio")
    all_returns = pd.concat([returns, portfolio], axis=1)
    rf_period = (1 + RISK_FREE_ANNUAL) ** (1 / periods) - 1
    metrics = []
    for name in all_returns.columns:
        r = all_returns[name].dropna()
        wealth = (1 + r).cumprod()
        cagr = wealth.iloc[-1] ** (periods / len(r)) - 1
        vol = r.std(ddof=1) * np.sqrt(periods)
        downside = np.sqrt(np.mean(np.minimum(r - rf_period, 0.0) ** 2)) * np.sqrt(periods)
        sharpe = (r.mean() - rf_period) / r.std(ddof=1) * np.sqrt(periods) if r.std(ddof=1) else np.nan
        sortino = (r.mean() - rf_period) * periods / downside if downside else np.nan
        beta = r.cov(returns[BENCHMARK]) / returns[BENCHMARK].var(ddof=1)
        hist_var = -np.quantile(r, 1 - CONFIDENCE)
        z = NormalDist().inv_cdf(CONFIDENCE)
        param_var = -(r.mean() - z * r.std(ddof=1))
        tail = r[r <= np.quantile(r, 1 - CONFIDENCE)]
        cvar = -tail.mean()
        metrics.append([name, cagr, vol, downside, sharpe, sortino, beta, drawdown(wealth).min(), hist_var, param_var, cvar])
    metric_df = pd.DataFrame(metrics, columns=["Asset", "CAGR", "Annualised Volatility", "Downside Deviation", "Sharpe Ratio", "Sortino Ratio", "Beta vs SPY", "Maximum Drawdown", "Historical VaR (95%)", "Parametric VaR (95%)", "CVaR / Expected Shortfall (95%)"]).set_index("Asset")

    covariance = returns.cov() * periods
    corr = returns.corr()
    port_vol = np.sqrt(weights @ covariance @ weights)
    marginal = covariance @ weights / port_vol
    component = weights * marginal
    risk_contribution = pd.DataFrame({
        "Weight": weights,
        "Marginal Contribution to Risk": marginal,
        "Contribution to Volatility": component,
        "% of Portfolio Volatility": component / port_vol,
    })
    return metric_df, corr, covariance, risk_contribution, portfolio


def monte_carlo(returns: pd.DataFrame, weights: pd.Series, periods: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(RANDOM_SEED)
    if periods == 12:
        mu, cov, steps = returns.mean().values, returns.cov().values, MONTE_CARLO_MONTHS
    else:
        mu, cov, steps = returns.mean().values, returns.cov().values, MONTE_CARLO_MONTHS * 21
    sims = rng.multivariate_normal(mu, cov, size=(MONTE_CARLO_SIMS, steps))
    sims = np.clip(sims, -0.99, None)
    port = np.einsum("sma,a->sm", sims, weights.values)
    terminal = START_VALUE * np.prod(1 + port, axis=1)
    mc = pd.DataFrame({"Terminal Value": terminal})
    summary = pd.DataFrame({
        "Statistic": ["5th percentile", "Median", "Mean", "95th percentile", "Probability below start"],
        "Value": [np.quantile(terminal, 0.05), np.median(terminal), terminal.mean(), np.quantile(terminal, 0.95), np.mean(terminal < START_VALUE)],
    })
    return mc, summary


def stress_tests(weights: pd.Series) -> pd.DataFrame:
    scenarios = {
        "2008-style equity crash": [-0.55, -0.70, -0.37, -0.42, 0.05, 0.15, 0.02],
        "March 2020 liquidity shock": [-0.38, -0.48, -0.125, -0.077, -0.006, 0.035, 0.00],
        "2022 inflation and rate shock": [-0.64, -0.75, -0.18, -0.33, -0.004, -0.15, 0.015],
        "Bitcoin falls 60%": [-0.60, -0.75, -0.10, -0.15, 0.05, 0.05, 0.00],
        "MSTR falls substantially more than Bitcoin": [-0.35, -0.65, -0.08, -0.12, 0.03, 0.03, 0.00],
        "MSTR NAV premium collapses": [0.00, -0.45, 0.00, 0.00, 0.00, 0.00, 0.00],
        "Bitcoin rises while MSTR underperforms": [0.50, 0.15, 0.08, 0.10, 0.02, 0.01, 0.03],
        "Gold rallies while equities fall": [-0.20, -0.35, -0.25, -0.30, 0.25, 0.08, 0.02],
        "Bonds and equities fall together": [-0.30, -0.45, -0.20, -0.28, -0.05, -0.15, 0.02],
        "All risky assets correlate in a panic": [-0.45, -0.60, -0.30, -0.35, -0.12, -0.10, 0.00],
        "Prolonged sideways market, high volatility": [0.00, -0.10, 0.01, 0.00, 0.03, 0.00, 0.04],
        "Concentration drift after crypto outperformance": [1.50, 2.00, 0.15, 0.18, 0.05, 0.02, 0.04],
    }
    rows = []
    for name, shocks in scenarios.items():
        shock = pd.Series(shocks, index=ASSETS)
        end_weights = weights * (1 + shock) / (weights * (1 + shock)).sum()
        rows.append([name, *shocks, float(weights @ shock), float((end_weights**2).sum()), float(end_weights["BTC"] + end_weights["MSTR"])])
    return pd.DataFrame(rows, columns=["Scenario", *ASSETS, "Portfolio Impact", "Post-Shock HHI", "Post-Shock BTC+MSTR Weight"])


def make_charts(output: Path, corr: pd.DataFrame, paths: pd.DataFrame, portfolio: pd.Series, mc: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid")
    output.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(9, 7))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, square=True)
    plt.title("Asset Return Correlations")
    plt.tight_layout(); plt.savefig(output / "correlation_heatmap.png", dpi=180); plt.close()

    paths.plot(figsize=(10, 5), linewidth=2)
    plt.title("Portfolio Growth: Rebalancing Comparison"); plt.ylabel("Portfolio Value ($)"); plt.xlabel("")
    plt.tight_layout(); plt.savefig(output / "equity_curve.png", dpi=180); plt.close()

    wealth = START_VALUE * (1 + portfolio).cumprod()
    (drawdown(wealth) * 100).plot(figsize=(10, 4), color="#D1495B", linewidth=1.8)
    plt.fill_between(wealth.index, drawdown(wealth) * 100, 0, color="#D1495B", alpha=0.2)
    plt.title("Portfolio Drawdown"); plt.ylabel("Drawdown (%)"); plt.xlabel("")
    plt.tight_layout(); plt.savefig(output / "drawdown.png", dpi=180); plt.close()

    plt.figure(figsize=(9, 5)); sns.histplot(mc["Terminal Value"], bins=70, color="#2C7FB8")
    plt.axvline(START_VALUE, color="#D1495B", linestyle="--", label="Starting value")
    plt.title("Monte Carlo 5-Year Terminal Values"); plt.xlabel("Terminal Value ($)"); plt.legend()
    plt.tight_layout(); plt.savefig(output / "monte_carlo.png", dpi=180); plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Portfolio risk and stress-testing engine")
    parser.add_argument("--prices", type=Path, default=Path("data/monthly_adjusted_prices.csv"))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument("--download", action="store_true", help="Download daily adjusted closes with yfinance")
    parser.add_argument("--start", default="2021-01-01")
    parser.add_argument("--end", default="2026-01-01")
    args = parser.parse_args()

    # GitHub's browser uploader may flatten the public package. Support the
    # same bundled price file at repository root as a no-configuration fallback.
    if not args.download and not args.prices.exists():
        flat_fallback = Path("monthly_adjusted_prices.csv")
        if flat_fallback.exists():
            args.prices = flat_fallback

    prices = download_prices(args.start, args.end) if args.download else load_prices(args.prices)
    returns = prices.pct_change().dropna()
    periods = infer_periods(returns.index)
    metrics, corr, covariance, risk_contribution, portfolio = compute_metrics(returns, WEIGHTS, periods)
    paths = portfolio_paths(returns, WEIGHTS)
    mc, mc_summary = monte_carlo(returns, WEIGHTS, periods)
    stress = stress_tests(WEIGHTS)
    rolling = pd.DataFrame(index=returns.index)
    window = 12 if periods == 12 else 63
    rolling["Portfolio Volatility"] = portfolio.rolling(window).std() * np.sqrt(periods)
    rolling["BTC-MSTR Correlation"] = returns["BTC"].rolling(window).corr(returns["MSTR"])
    rolling["SPY-IEF Correlation"] = returns["SPY"].rolling(window).corr(returns["IEF"])

    args.output.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(args.output / "risk_metrics.csv")
    corr.to_csv(args.output / "correlation_matrix.csv")
    covariance.to_csv(args.output / "annualised_covariance_matrix.csv")
    risk_contribution.to_csv(args.output / "risk_contributions.csv")
    paths.to_csv(args.output / "rebalancing_comparison.csv")
    rolling.to_csv(args.output / "rolling_risk_metrics.csv")
    mc_summary.to_csv(args.output / "monte_carlo_summary.csv", index=False)
    mc.to_csv(args.output / "monte_carlo_terminal_values.csv", index=False)
    stress.to_csv(args.output / "stress_test_results.csv", index=False)
    port_vol = metrics.loc["Portfolio", "Annualised Volatility"]
    diversification_ratio = float((WEIGHTS * returns.std(ddof=1) * np.sqrt(periods)).sum() / port_vol)
    summary = pd.DataFrame({
        "Metric": ["Weight HHI", "Effective number of positions", "BTC + MSTR weight", "BTC + MSTR share of volatility", "Diversification ratio"],
        "Value": [float((WEIGHTS**2).sum()), float(1 / (WEIGHTS**2).sum()), float(WEIGHTS["BTC"] + WEIGHTS["MSTR"]), float(risk_contribution.loc[["BTC", "MSTR"], "% of Portfolio Volatility"].sum()), diversification_ratio],
    })
    summary.to_csv(args.output / "portfolio_summary.csv", index=False)
    make_charts(args.output, corr, paths, portfolio, mc)
    print(metrics.round(4).to_string())
    print("\nRisk contribution\n", risk_contribution.round(4).to_string())
    print("\nMonte Carlo\n", mc_summary.to_string(index=False))


if __name__ == "__main__":
    main()
