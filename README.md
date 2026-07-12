# Portfolio Risk & Stress-Testing Engine

A public portfolio-risk model analysing volatility, drawdowns, correlations, VaR, Expected Shortfall, concentration, risk contribution, rebalancing and historical-style stress scenarios.

![Portfolio risk model preview](portfolio-risk.svg)

## Headline finding

The sample portfolio contains seven tickers, but its economic risk is not evenly diversified. Bitcoin and MSTR are 25% of capital yet contribute approximately 74.5% of modelled portfolio volatility over the bundled sample.

MSTR is a separate listed security, but it is not independent diversification from Bitcoin. It combines Bitcoin sensitivity with equity-market, financing, dilution, leverage and NAV-premium risks.

## Public example portfolio

| Asset | Proxy | Weight | Role |
| --- | --- | ---: | --- |
| Bitcoin | BTC-USD | 15% | Digital asset |
| Strategy Inc. | MSTR | 10% | Bitcoin treasury equity |
| S&P 500 | SPY | 25% | US large-cap equity |
| Nasdaq-100 | QQQ | 20% | Growth equity |
| Gold | GLD | 10% | Real asset |
| US Treasuries | IEF | 10% | 7-10 year government bonds |
| Cash | BIL | 10% | 1-3 month T-bill proxy |

The portfolio is illustrative and contains no private balances or transactions.

## Included analytics

- Annualised return, volatility and downside deviation
- Correlation and annualised covariance matrices
- Beta to SPY, Sharpe ratio and Sortino ratio
- Equity curves and maximum drawdowns
- Historical and parametric Value at Risk
- Conditional Value at Risk / Expected Shortfall
- Marginal and component contribution to volatility
- Weight concentration, effective position count and diversification ratio
- Rolling volatility and rolling correlations
- Monthly, annual and buy-and-hold rebalancing comparisons
- 10,000-path, five-year Monte Carlo simulation
- Twelve historical-style and illustrative stress scenarios
- Editable custom stress tests

## Repository contents

| File / folder | Purpose |
| --- | --- |
| `Portfolio_Risk_Stress_Testing_Engine.xlsx` | Formula-driven public Excel model with 15 worksheets |
| `portfolio_risk_engine.py` | Reproducible analytics and chart-generation script |
| `requirements.txt` | Python dependencies |
| `Portfolio_Risk_Memo.pdf` | Two-page public risk memo |
| `METHODOLOGY.md` | Formula definitions, architecture and limitations |
| `portfolio-risk.svg` | Website and repository preview |
| `data/` | Fixed public adjusted-price and return dataset |
| `outputs/` | Exported metrics, charts and simulation results |

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python portfolio_risk_engine.py
```

The default command reads `data/monthly_adjusted_prices.csv` and writes results to `outputs/`. If the repository was uploaded through GitHub's browser using the flat package, the script automatically falls back to `monthly_adjusted_prices.csv` in the repository root.

To use a clean replacement CSV:

```bash
python portfolio_risk_engine.py --prices path/to/adjusted_prices.csv --output outputs/custom
```

The CSV must contain:

```text
Date,BTC,MSTR,SPY,QQQ,GLD,IEF,CASH
```

To request daily adjusted-close downloads through `yfinance`:

```bash
python portfolio_risk_engine.py --download --start 2021-01-01 --end 2026-01-01
```

Live downloads depend on the availability and terms of the external data provider. The fixed dataset makes the public repository reproducible even when a live API is unavailable.

## Data period and conventions

- Price observations: month-end adjusted prices from 31 December 2020 to 31 December 2025
- Return observations: 60 monthly returns from January 2021 to December 2025
- Benchmark: SPY
- Cash proxy: BIL, not literal bank cash
- Risk-free assumption: 3.0% annually, editable in Excel
- VaR horizon and confidence: one month at 95%
- Monte Carlo: 10,000 paths, 60 months, seed 42

Adjusted-price pages are cited in the workbook and [METHODOLOGY.md](METHODOLOGY.md). Primary context includes the [SEC Investor.gov diversification guide](https://www.investor.gov/additional-resources/general-resources/publications-research/info-sheets/beginners-guide-asset) and [Strategy Inc.'s FY2025 filing](https://www.sec.gov/Archives/edgar/data/1050446/000105044626000020/mstr-20251231.htm).

## Important interpretation

This project separates four categories:

- Historical facts: imported adjusted-price observations.
- Model outputs: metrics calculated from the sample.
- Illustrative assumptions: weights, risk-free rate, stress shocks and simulation structure.
- Forecasts: none. Scenario outcomes and Monte Carlo percentiles are not price targets or guarantees.

## Limitations

Monthly data misses intramonth drawdowns. Historical correlations, beta and volatility can change during a crisis. Parametric VaR assumes a normal distribution. Monte Carlo uses historical mean and covariance and therefore does not capture full fat-tail, liquidity, regime, tax, transaction-cost or funding risk.

This project is for analytical demonstration and is not investment advice.

## Author

Thomas Rule - [GitHub](https://github.com/thomasrbuilds) | [Portfolio](https://thomasrbuilds.github.io)
