# Day 1 Notes

Day 1 only collects and organizes data. It does not make valuation assumptions yet.

## Reported SEC Data

The processed historical dataset uses Adobe's annual 10-K facts from SEC EDGAR.

The first revenue value retrieved was:

```text
Fiscal year: 2021
XBRL tag: Revenues
Value: 15,785,000,000 USD
Form: 10-K
Filed: 2022-01-21
Period end: 2021-12-03
Accession number: 0000796343-22-000032
```

This means the number came from Adobe's official annual filing, not from a finance website.

## Market Data

Yahoo Finance via `yfinance` was used for market data such as share price, market capitalization, beta, and shares outstanding.

These values can change frequently. The saved file is a snapshot taken when the script was run.

## No DCF Assumptions Yet

The project has not yet selected:

- revenue growth assumptions;
- EBIT margin assumptions;
- tax rate assumptions;
- WACC assumptions;
- terminal growth assumptions.

Those assumptions belong to later stages.
