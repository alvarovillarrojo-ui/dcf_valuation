# SEC EDGAR Notes

This note explains the SEC data source used on Day 1 in simple language.

## What SEC EDGAR Is

SEC EDGAR is the public filing system of the U.S. Securities and Exchange Commission. Public companies use it to submit official documents that investors can read.

For this project, SEC EDGAR is the main source for Adobe's accounting data because it comes from Adobe's official filings.

## What a 10-K Is

A 10-K is a company's annual report filed with the SEC. It includes audited financial statements, notes, business discussion, risk factors, and management commentary.

For a DCF model, the 10-K is useful because it contains full-year revenue, operating income, cash flow, cash, debt, and other items.

## What a 10-Q Is

A 10-Q is a quarterly report. It is useful for updating a valuation during the year, but Day 1 focuses mainly on annual 10-K data to keep the first version simple.

## What XBRL Means

XBRL is a structured data format used in financial reporting. Instead of only publishing numbers inside a PDF or HTML report, companies attach tags to financial values.

For example, Adobe's revenue can be found under the XBRL tag `Revenues`.

## What a CIK Number Is

A CIK is the SEC's unique company identifier. Tickers can change, but the CIK identifies the filer inside SEC systems.

Adobe's CIK is:

```text
0000796343
```

The SEC Company Facts URL used in this project is:

```text
https://data.sec.gov/api/xbrl/companyfacts/CIK0000796343.json
```

## What the SEC Company Facts API Is

The SEC Company Facts API is a structured JSON file containing many XBRL-tagged facts reported by one company.

In this project, `src/data_loader.py` downloads Adobe's Company Facts file and saves it to:

```text
data/raw/adbe_sec_companyfacts.json
```

## What an XBRL Financial Tag Is

An XBRL tag is the official label attached to a reported financial number. Examples used on Day 1 include:

- `Revenues`
- `OperatingIncomeLoss`
- `IncomeTaxExpenseBenefit`
- `DepreciationDepletionAndAmortization`
- `PaymentsToAcquirePropertyPlantAndEquipment`
- `CashAndCashEquivalentsAtCarryingValue`
- `LongTermDebt`
- `AssetsCurrent`
- `LiabilitiesCurrent`

## Why Similar Concepts Can Use Different Tags

Companies may report similar financial concepts using different tags because accounting presentations change, reporting standards evolve, and companies can choose tags that best match their statement wording.

In Adobe's case, long-term debt needed a fallback tag. The script also adds any separately reported current debt to long-term debt to calculate total debt. That matters in FY2022 and FY2024, when the current portion was not zero.

## Why Fiscal Years Need Care

Adobe's fiscal year does not always end on December 31. For example, the 2025 fiscal year in the downloaded SEC data ended on 2025-11-28.

That is why the dataset stores both:

- `fiscal_year`, the year Adobe labels the filing with;
- `period_end`, the actual date the financial period ended.

This matters because a DCF should compare like-for-like annual periods.
