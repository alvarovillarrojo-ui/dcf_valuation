# Adobe DCF Valuation Tool

This project is a simplified finance-oriented Python project for valuing Adobe Inc. (`ADBE`) using a discounted cash flow (DCF) model.

The first version is intentionally simple. It is designed to be understandable for someone learning financial data sources, Python project structure, and GitHub workflows.

## Project Objective

The objective is to build a clear valuation workflow that:

- collects historical financial statement data from SEC EDGAR;
- collects market data from Yahoo Finance;
- organizes approximately five fiscal years of Adobe data;
- prepares the inputs needed for a future FCFF-based DCF valuation.

This is not a machine-learning project and it is not a stock-price prediction model.

## Why Adobe?

Adobe is a large, profitable public company with regular SEC filings and a well-known business model. That makes it a useful first case study for learning corporate finance, equity research, and valuation.

## Data Sources

### SEC EDGAR

SEC EDGAR is the official public filing system used by listed companies in the United States. Adobe files annual reports and quarterly reports there.

For this project, SEC EDGAR is the primary source for accounting data such as revenue, operating income, cash, debt, depreciation and amortization, and capital expenditure.

### Yahoo Finance

Yahoo Finance is used for market data such as recent share price, market capitalization, beta, and shares outstanding. It is not treated as the main accounting source.

## Methodology

The final valuation will use free cash flow to the firm (FCFF):

```text
FCFF = EBIT x (1 - Tax Rate) + D&A - CapEx - Change in NWC
```

Day 1 does not build the DCF yet. It only creates the repository and collects the first raw and processed datasets.

## Project Structure

```text
adobe-dcf-valuation/
├── data/
│   ├── raw/
│   ├── processed/
│   └── assumptions/
├── notebooks/
│   ├── 01_data_collection.ipynb
│   └── 02_dcf_valuation.ipynb
├── src/
│   ├── data_loader.py
│   └── dcf.py
├── output/
├── README.md
├── requirements.txt
├── .gitignore
└── LICENSE
```

## How To Install

```bash
pip install -r requirements.txt
```

## How To Run Day 1 Data Collection

```bash
python src/data_loader.py
```

## Current Status

Day 1 focuses on:

- repository structure;
- SEC EDGAR explanation;
- Adobe CIK identification;
- first SEC Company Facts download;
- first Yahoo Finance market data download;
- a simple historical dataset.

The DCF model will be added later.

## Limitations

This project is educational. Valuation assumptions are not facts, and later stages will clearly separate reported data, market data, calculated values, and assumptions.

## Future Improvements

- Add five-year historical ratio analysis.
- Add five-year FCFF forecast.
- Add WACC calculation.
- Add terminal value and enterprise value.
- Add sensitivity analysis.
- Add charts and a valuation summary.
