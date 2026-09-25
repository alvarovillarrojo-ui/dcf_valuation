# Base-Case Assumption Notes

These are editable judgments for a learning DCF. They are not Adobe's reported forecasts. Rates in `base_case.json` are decimals: `0.11` means 11%.

| Input | Base case | Why it was chosen |
| --- | ---: | --- |
| FY2026-FY2030 revenue growth | 11%, 10%, 9%, 8%, 7% | FY2022-FY2025 annual growth was roughly 10%-12%; Adobe's [Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm) reports 13% quarterly revenue growth. The forecast tapers gradually. |
| EBIT margin | 35% each year | FY2021-FY2025 margins ranged from 31.3% to 36.8%; FY2025 was 36.6%. |
| Tax rate | 21% | A rounded normalized assumption near the FY2022-FY2024 effective rates of about 20%; FY2025 was 18.4%. |
| Depreciation and amortization / revenue | 3.8% | FY2025 was 3.4%; the recent three-year range was 3.4%-4.5%. |
| CapEx / revenue | 1.2% | A rounded level between the FY2023 1.9% and FY2024-FY2025 lower rates. |
| Operating NWC / revenue | -27% | The FY2021-FY2025 range was approximately -25.7% to -27.9%. |
| Equity risk premium | 5.0% | Illustrative analyst assumption for CAPM; change it in sensitivity work if needed. |
| Terminal growth | 2.5% | Illustrative long-run nominal growth assumption, lower than the explicit revenue forecast. |

The observed September 24, 2026 U.S. Treasury [10-year yield](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value_month=202609&type=daily_treasury_yield_curve) was **5.18%**. The same date's [Yahoo Finance](https://finance.yahoo.com/quote/ADBE/) snapshot gives beta **1.417**, price **$238.93**, and market capitalization **$94.975 billion**. The risk-free rate and beta are observed inputs, not analyst assumptions.

Cost of debt is calculated as FY2025 SEC interest expense **$263 million** divided by average FY2024-FY2025 debt **($5.628 billion + $6.210 billion) / 2**, or **4.44%**. It is a historical approximation; it does not represent the yield on every outstanding Adobe bond.

The [FY2025 10-K](https://www.sec.gov/Archives/edgar/data/796343/000079634326000003/adbe-20251128.htm) is the baseline for revenue and ratios. The [fiscal Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm) supplies the newer equity-bridge inputs: cash **$4.359 billion**, short-term investments **$1.280 billion**, current debt **$1.597 billion**, long-term debt **$4.766 billion**, and quarterly diluted weighted-average shares **395.5 million**.

Operating NWC is `current assets - cash - short-term investments - current liabilities + current debt`. FY2021 has no separate current-debt XBRL fact, and its [10-K balance sheet](https://www.sec.gov/Archives/edgar/data/796343/000079634322000032/adbe-20211203.htm) has no current debt line, so the historical NWC table records zero for that year. In FY2022 and FY2024, total debt includes the separately reported current portion. Short-term investments are excluded from NWC and added to the enterprise-to-equity bridge.

The model is dated. FY2026 is treated as a full forecast year from FY2025 results even though Q3 FY2026 was already published. A professional current valuation would build a trailing-twelve-month or remaining-year forecast and revisit the assumptions.
