# Adobe DCF valuation summary

- Market price date: 2026-09-24T20:00:01+00:00
- Latest annual baseline: fiscal 2025
- Latest balance sheet: 2026-08-28 (10-Q, filed 2026-09-22)

| Calculation | Base case |
| --- | ---: |
| Market price | $238.93 |
| Risk-free rate | 5.18% |
| Beta | 1.417 |
| Equity risk premium (assumption) | 5.00% |
| Cost of equity | 12.27% |
| Cost of debt (2025 interest / average 2024-25 debt) | 4.44% |
| WACC | 11.72% |
| Terminal growth (assumption) | 2.50% |
| PV of forecast FCFF | $36.36 billion |
| PV of terminal value | $74.81 billion |
| Enterprise value | $111.17 billion |
| Cash (latest 10-Q) | $4.36 billion |
| Short-term investments (latest 10-Q) | $1.28 billion |
| Debt (latest 10-Q) | $6.36 billion |
| Equity value | $110.45 billion |
| Diluted shares (latest quarterly average) | 395.5 million |
| Intrinsic value per share | $279.26 |
| Upside / downside | +16.9% |

- FCFF = EBIT x (1 - tax rate) + depreciation - CapEx - change in operating NWC.
- Enterprise value = PV of five forecast FCFFs + PV of terminal value.
- Equity value = enterprise value + cash + short-term investments - debt.

Sources: [SEC Company Facts](https://data.sec.gov/api/xbrl/companyfacts/CIK0000796343.json), [Adobe fiscal Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm), [Yahoo Finance](https://finance.yahoo.com/quote/ADBE/), [U.S. Treasury 10-year yield on September 24, 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value_month=202609&type=daily_treasury_yield_curve).

This is an illustrative model. The 2026-2030 growth rates, margins, normalized tax rate, equity risk premium, working-capital ratio, and terminal growth are assumptions. The forecast starts from fiscal 2025 annual results and does not separately model the remaining months of fiscal 2026. See `data/assumptions/base_case.json` and `output/sensitivity.csv`.
