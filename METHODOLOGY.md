# Methodology

## 1. Objective

The engine asks a practical risk question: what happens when a diversified-looking portfolio experiences a crash, volatility spike, correlation increase or severe loss in a concentrated position?

The model is designed for transparency, auditability and public demonstration. It does not attempt to predict markets.

## 2. Architecture

The workflow has three linked layers:

1. A fixed public adjusted-price dataset for reproducibility.
2. A formula-driven Excel workbook for inspection, scenario changes and presentation.
3. A Python engine for repeatable analytics, chart exports and Monte Carlo simulation.

The Excel workbook contains:

- Dashboard
- Portfolio Inputs
- Asset Returns
- Risk Metrics
- Correlation Matrix
- Risk Contribution
- Drawdown Analysis
- VaR and CVaR
- Historical Stress Tests
- Custom Stress Tests
- Monte Carlo
- Rebalancing
- Sources
- Methodology Notes
- Checks

## 3. Data

### 3.1 Bundled data

The public workbook uses month-end adjusted prices from 31 December 2020 through 31 December 2025. This produces 60 aligned monthly return observations.

| Model label | Source symbol | Public source |
| --- | --- | --- |
| BTC | BTC-USD | https://www.digrin.com/stocks/detail/BTC-USD/price |
| MSTR | MSTR | https://www.digrin.com/stocks/detail/MSTR/price |
| SPY | SPY | https://www.digrin.com/stocks/detail/SPY/price |
| QQQ | QQQ | https://www.digrin.com/stocks/detail/QQQ/price |
| GLD | GLD | https://www.digrin.com/stocks/detail/GLD/price |
| IEF | IEF | https://www.digrin.com/stocks/detail/IEF/price |
| CASH | BIL | https://www.digrin.com/stocks/detail/BIL/price |

Data was retrieved on 11 July 2026. The fixed CSV is included so the repository does not depend on a live API. BIL is a traded T-bill ETF proxy and is not identical to bank cash.

### 3.2 Primary context

- [SEC Investor.gov diversification guide](https://www.investor.gov/additional-resources/general-resources/publications-research/info-sheets/beginners-guide-asset)
- [Strategy Inc. FY2025 filing - Bitcoin market-price risk](https://www.sec.gov/Archives/edgar/data/1050446/000105044626000020/mstr-20251231.htm)
- [FRED S&P 500 series and index note](https://fred.stlouisfed.org/series/SP500)
- [Federal Reserve / FRED 10-year Treasury yield](https://fred.stlouisfed.org/series/DGS10)

The workbook uses ETF adjusted returns for portfolio calculations; FRED sources provide primary market and rate context rather than the return series.

## 4. Return and path calculations

For asset \(i\) in period \(t\):

\[
r_{i,t}=\frac{P_{i,t}}{P_{i,t-1}}-1
\]

For fixed weights \(w_i\), the rebalanced portfolio return is:

\[
r_{p,t}=\sum_i w_i r_{i,t}
\]

Cumulative wealth is calculated by compounding successive returns. Maximum drawdown is the minimum percentage decline from the previous cumulative wealth peak.

## 5. Risk metrics

### Annualised volatility

Monthly sample standard deviation multiplied by \(\sqrt{12}\).

### Downside deviation

The square root of the mean squared return shortfall below the monthly risk-free threshold, annualised by \(\sqrt{12}\).

### Sharpe ratio

Mean excess monthly return divided by monthly return volatility, multiplied by \(\sqrt{12}\).

### Sortino ratio

Annualised mean excess return divided by annualised downside deviation.

### Beta

\[
\beta_i=\frac{\operatorname{Cov}(r_i,r_{SPY})}{\operatorname{Var}(r_{SPY})}
\]

### Historical VaR

The negative empirical 5th percentile of monthly returns. It estimates a one-month loss threshold at 95% confidence; it is not a maximum loss.

### Parametric VaR

\[
VaR_{95}=-(\mu-1.644853627\sigma)
\]

This version assumes normally distributed monthly returns.

### Expected Shortfall

The negative mean return among observations at or below the historical 5th percentile.

## 6. Correlation, covariance and risk contribution

The covariance matrix is annualised by multiplying monthly sample covariance by 12.

Portfolio volatility is:

\[
\sigma_p=\sqrt{w'\Sigma w}
\]

Marginal contribution to risk for asset \(i\) is:

\[
MCR_i=\frac{(\Sigma w)_i}{\sigma_p}
\]

Component contribution is \(w_i\times MCR_i\). Dividing component contribution by portfolio volatility produces each asset's percentage share of portfolio volatility.

The diversification ratio is:

\[
DR=\frac{\sum_i w_i\sigma_i}{\sigma_p}
\]

Weight concentration uses the Herfindahl-Hirschman Index:

\[
HHI=\sum_i w_i^2
\]

The effective position count is \(1/HHI\).

## 7. Rebalancing

Three historical paths are shown:

- Monthly rebalanced: strategic weights restored every month.
- Annual rebalanced: strategic weights restored when the calendar year changes.
- Buy and hold: initial holdings drift with market performance.

These paths omit taxes, transaction costs, bid-ask spreads and market impact.

## 8. Stress tests

Stress-test portfolio impact is the weighted sum of asset shocks before rebalancing. The workbook also calculates post-shock weights and HHI.

The 2008 and March 2020 cases are explicitly labelled historical-style analogues. They are not literal replays because the modern BTC/MSTR exposure and MSTR capital structure are not directly comparable across those dates. The 2022 case is historically anchored but simplified to a single shock vector. Other rows are illustrative sensitivity cases.

Stress scenarios are assumptions, not forecasts.

## 9. Monte Carlo

The Python engine estimates the historical monthly mean vector and covariance matrix, then samples 10,000 correlated multivariate-normal return paths over 60 months. Portfolio returns use fixed strategic weights. The random seed is 42.

This construction preserves estimated linear covariance but does not adequately represent:

- Fat tails and skew
- Volatility clustering
- Liquidity gaps
- Structural breaks
- Dynamic correlations
- Financing or margin constraints
- Taxes and trading costs

The historically strong BTC and MSTR sample raises simulated terminal values. Monte Carlo percentiles are model outputs, not expected returns or forecasts.

## 10. Model checks

The workbook includes visible checks for:

- Weights summing to 100%
- Return observation count
- Source start and end dates
- Risk contributions summing to 100%
- Correlation diagonal integrity
- Monte Carlo simulation count
- Custom stress base-case impact

All checks must display `OK` before publication.

## 11. Limitations

- Five years is a short sample and includes unusually strong performance for some risk assets.
- Month-end observations miss intramonth drawdowns and reduce VaR tail observations.
- Adjusted-price quality depends on the third-party source.
- Historical relationships may fail under future regimes.
- MSTR's risk changes with its Bitcoin holdings, financing mix, share issuance, preferred securities, debt and NAV premium.
- The model excludes taxes, fees, slippage, liquidity, borrow, funding, leverage limits and investor-specific constraints.

The engine is a decision-support demonstration, not investment advice.
