# Mutual Fund Risk-Adjusted Performance Analysis

**Risk-adjusted performance of the Chinese mutual-fund market: a 60-month empirical study, framed around asset allocation — where does the money go.**

## Overview

**v3 (Dec 2026): new Streamlit product layer — `app.py` "Allocation Studio": fund rankings with filters, category risk/return dashboard, and an executable allocation plan (three schemes from `scripts/allocation_optimizer.py`, manual slider override, CSV export benchmarked against the equal-weight Sharpe 0.1575).** The study is now a working tool, not just a report.

Comprehensive empirical analysis of 63 mutual funds across 7 asset categories over 60 months (Nov 2015 – Oct 2020), evaluating risk-adjusted performance using Sharpe Ratio, Treynor Ratio, Jensen's Alpha, Sortino Ratio, Information Ratio, and M² measure.

> **Positioning:** the contribution is *asset allocation*, not performance ranking per se — the efficient-frontier and category-level results tell a fund manager where the money should go across the seven classes, in the same spirit as the FOMC flows study (dechang64/monetary-policy-lab).

## Repository Structure

```
├── data/                                 # Analysis results (CSV)
│   ├── mf_descriptive_stats.csv          # Descriptive statistics
│   ├── mf_risk_metrics.csv               # Downside risk metrics
│   ├── mf_risk_adjusted_performance.csv  # Sharpe, Treynor, Jensen, Sortino, IR, M²
│   ├── mf_capm_regression.csv            # CAPM regression (alpha, beta, t-stats)
│   ├── mf_category_analysis.csv          # Category-level comparison
│   ├── mf_correlation_matrix.csv         # Return correlation matrix
│   ├── mf_portfolio_optimization.csv     # Efficient frontier portfolios
│   ├── mf_sharpe_significance.csv        # Sharpe ratio significance tests
│   └── mf_comprehensive_ranking.csv      # Final comprehensive ranking
├── figures/                              # Generated figures
│   ├── mf_fig1_risk_return.png           # Risk-return scatter plot
│   ├── mf_fig2_sharpe_comparison.png     # Sharpe ratio by category
│   ├── mf_fig3_cumulative_returns.png    # Cumulative returns
│   ├── mf_fig4_efficient_frontier.png    # Efficient frontier
│   ├── mf_fig5_jensen_alpha_boxplot.png  # Jensen Alpha distribution
│   ├── mf_fig6_correlation_heatmap.png   # Correlation heatmap
│   ├── mf_fig7_rolling_sharpe.png        # 24-month rolling Sharpe
│   └── mf_fig8_drawdown.png              # Maximum drawdown analysis
└── scripts/
    └── mf_risk_adjusted_analysis.py      # Complete analysis pipeline
```

## Asset Categories

| Category | Funds | Description |
|----------|-------|-------------|
| Large-Cap | 10 | Large-cap equity funds |
| Small-Cap | 10 | Small-cap equity funds |
| Emerging Market | 8 | Emerging market equity funds |
| Developed Market | 10 | Developed market equity funds |
| Real Asset | 8 | Real asset & commodity funds |
| Corporate Bond | 10 | Corporate bond funds |
| Government Bond | 7 | Government bond funds |

## Key Findings

- **Best Sharpe Ratio**: PXSGX (0.3645), Small-Cap
- **Highest Jensen Alpha**: PXSGX (12.27% annualized), Small-Cap
- **Significant positive Alpha**: 2 funds
- **Significant negative Alpha**: 6 funds
- **Best category**: Large-Cap (avg Sharpe 0.244)
- **Worst category**: Real Asset (avg Sharpe -0.021)
- **Optimal portfolio**: 11.87% annual return, 7.80% volatility, SR=0.384

## Methodology

- **Sharpe Ratio**: (R_p - R_f) / σ_p
- **Treynor Ratio**: (R_p - R_f) / β_p
- **Jensen's Alpha**: CAPM regression α
- **Sortino Ratio**: (R_p - R_f) / σ_downside
- **Information Ratio**: (R_p - R_b) / TE
- **M² Measure**: R_f + SR × σ_market
- **Portfolio Optimization**: Mean-Variance (Markowitz)
