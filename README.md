# Adobe DCF Valuation Tool

A small Python project that values Adobe Inc. (`ADBE`) with a five-year discounted cash flow (DCF) model. It uses SEC EDGAR for company accounts, Yahoo Finance for market data, and clearly labeled assumptions for the forecast. It is a finance learning exercise, not a stock-price prediction model.

Adobe is a useful first case because it has five years of accessible SEC filings, positive operating income, and a business that can be discussed in a corporate finance interview.

## Base-Case Result

Market snapshot: September 24, 2026, 20:00 UTC. Latest balance sheet: Adobe's fiscal Q3 2026 10-Q, period ended August 28, 2026. Forecast baseline: fiscal 2025 10-K.

| Result | Value |
| --- | ---: |
| Five forecast years | FY2026-FY2030 |
| WACC | 11.72% |
| Terminal growth assumption | 2.50% |
| Enterprise value | $111.17 billion |
| Equity value | $110.45 billion |
| Intrinsic value per diluted share | **$279.26** |
| Yahoo Finance market price | $238.93 |
| Model upside / downside | **+16.9%** |

The result depends heavily on assumptions. The discounted terminal value is $74.81 billion, about 67% of enterprise value. The [sensitivity table](output/sensitivity.csv) shows how the answer changes when WACC or terminal growth changes.

## Where the Inputs Come From

| Input | Value used | Source or status |
| --- | ---: | --- |
| FY2025 revenue and EBIT | $23.769bn; $8.706bn | Adobe [FY2025 10-K](https://www.sec.gov/Archives/edgar/data/796343/000079634326000003/adbe-20251128.htm), through [SEC Company Facts](https://data.sec.gov/api/xbrl/companyfacts/CIK0000796343.json) |
| FY2025 depreciation and CapEx | $0.818bn; $0.179bn | Same SEC 10-K |
| FY2025 interest expense | $0.263bn | Same SEC 10-K; used to estimate cost of debt |
| Cash, short-term investments, total debt | $4.359bn; $1.280bn; $6.363bn | Adobe [fiscal Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm) |
| Diluted shares | 395.5 million | Latest three-month diluted weighted average in the same 10-Q |
| Price, market cap, beta | $238.93; $94.975bn; 1.417 | [Yahoo Finance](https://finance.yahoo.com/quote/ADBE/) via `yfinance`, September 24 snapshot |
| 10-year U.S. Treasury yield | 5.18% | [U.S. Treasury daily rates](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value_month=202609&type=daily_treasury_yield_curve), September 24, 2026 |
| Forecast drivers, equity risk premium, terminal growth | See below | Analyst assumptions in [base_case.json](data/assumptions/base_case.json) |

All SEC values are in USD. The [source-by-source file](data/processed/adbe_sec_historical_long.csv) records the XBRL tag, filing date, period end, and accession number for the annual figures. The [SEC guide](docs/sec_edgar_intro.md) explains EDGAR, 10-Ks, 10-Qs, XBRL, and CIKs in plain language.

## Historical Analysis and Forecast

Adobe's reported revenue rose from $15.785 billion in FY2021 to $23.769 billion in FY2025. Annual growth was approximately 10%-12% in FY2022-FY2025. EBIT margin ranged from 31.3% to 36.8%. The project calculates these ratios in [historical_analysis.csv](output/historical_analysis.csv).

Operating net working capital (NWC) is approximated as:

```text
current assets - cash - short-term investments - current liabilities + current debt
```

It was negative in each historical year. The current-debt addition keeps financing debt out of operating liabilities. Total debt is long-term debt plus current debt; the earlier Day 1 table understated FY2022 and FY2024 debt by omitting the current portion. The corrected data is committed here. The FY2021 [10-K balance sheet](https://www.sec.gov/Archives/edgar/data/796343/000079634322000032/adbe-20211203.htm) shows no current debt line, so the table records zero for that year.

The base case uses revenue growth of **11%, 10%, 9%, 8%, and 7%** for FY2026-FY2030, with a 35% EBIT margin, 21% normalized tax rate, depreciation at 3.8% of revenue, CapEx at 1.2% of revenue, and operating NWC at -27% of revenue. These are rounded judgments informed by the historical ratios, not reported company guidance. [Assumption notes](data/assumptions/base_case_notes.md) explain each choice.

```text
NOPAT = EBIT x (1 - tax rate)
FCFF = NOPAT + depreciation - CapEx - change in operating NWC
PV of FCFF in year t = FCFF / (1 + WACC)^t
Terminal value = FY2030 FCFF x (1 + terminal growth) / (WACC - terminal growth)
Enterprise value = PV of FY2026-FY2030 FCFF + PV of terminal value
Equity value = enterprise value + cash + short-term investments - debt
Intrinsic value per share = equity value / diluted shares
```

Cost of equity uses CAPM: 5.18% Treasury yield + 1.417 beta x 5.0% assumed equity risk premium = 12.27%. Cost of debt is estimated from FY2025 interest expense divided by average FY2024-FY2025 total debt = 4.44%. WACC weights the cost of equity by market capitalization and the after-tax cost of debt by latest reported debt.

## Sensitivity and Charts

The center of the WACC versus terminal growth table is the $279.26 base case (11.72% WACC, 2.5% terminal growth). Across the shown 5x5 combinations, values range from about $215 to $405 per share. The table is a range of model outputs, not a confidence interval.

![Adobe historical revenue and EBIT margin](output/historical_performance.png)

![Adobe forecast revenue and FCFF](output/forecast.png)

![WACC versus terminal growth sensitivity](output/sensitivity.png)

## Run the Project

Use Python 3.12 or a compatible recent Python version:

```bash
python -m pip install -r requirements.txt
python src/dcf.py
python -m unittest discover -s tests
```

The repository already includes the dated SEC and Yahoo snapshots, so `src/dcf.py` works without a network connection. To refresh the data, replace `contact@example.com` in `src/data_loader.py` with your own contact email, then run:

```bash
python src/data_loader.py
python src/dcf.py
```

The SEC asks automated requests to identify the requester. The loader selects the latest five annual filings in the SEC response, but the risk-free rate and forecast assumptions in `data/assumptions/base_case.json` will not update themselves. Review them after refreshing data. The two notebooks are guided walkthroughs of the saved data and calculations.

## Project Files

```text
data/raw/                         SEC Company Facts and Yahoo snapshot
data/processed/                   Annual SEC tables and latest 10-Q inputs
data/assumptions/                 Editable base case and its rationale
src/data_loader.py                 Download and organize reported data
src/dcf.py                         Calculate historical ratios and DCF
notebooks/01_data_collection.ipynb Inspect one SEC figure and saved data
notebooks/02_dcf_valuation.ipynb   Check FCFF, WACC, and equity bridge
output/                            Forecast, sensitivity, summary, charts
tests/test_dcf.py                  Core formula checks
docs/sec_edgar_intro.md            SEC terminology explained
```

## Limitations

This is an illustrative valuation built with AI assistance. The author should run the notebooks and be able to explain each source and formula before presenting it as personal work. The model starts from fiscal 2025 annual revenue even though a fiscal Q3 2026 report is available; it does not build a quarterly run rate or forecast only the remaining FY2026 months. The latest diluted share count is a quarterly weighted average, not an exact spot share count. The debt cost is an accounting proxy, not a current bond yield. NWC is a broad balance-sheet proxy. Acquisitions, share repurchases, debt changes, and stock compensation are not forecast separately. Valuation assumptions are uncertain and the model is not investment advice.

Possible extensions include a trailing-twelve-month baseline, scenario cases for growth and margin, a debt maturity schedule, and a fuller working-capital build. Comparable-company valuation and machine learning are outside this version's scope.
