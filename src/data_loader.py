"""Collect Adobe's annual SEC numbers and a Yahoo Finance snapshot."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf


project = Path(__file__).resolve().parent.parent
raw_folder = project / "data" / "raw"
processed_folder = project / "data" / "processed"
raw_folder.mkdir(parents=True, exist_ok=True)
processed_folder.mkdir(parents=True, exist_ok=True)

cik = "0000796343"  # Adobe's identifier at the SEC
url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
# Use your own contact email when running requests against the SEC.
headers = {"User-Agent": "Adobe DCF learning project contact@example.com"}

response = requests.get(url, headers=headers, timeout=30)
response.raise_for_status()
sec_data = response.json()
(raw_folder / "adbe_sec_companyfacts.json").write_text(
    json.dumps(sec_data, indent=2), encoding="utf-8"
)

# These are the SEC labels for the numbers we want to collect.
# Adobe has used several labels for debt, so we try them in order.
tags = {
    "revenue": ["Revenues"],
    "operating_income": ["OperatingIncomeLoss"],
    "income_tax_expense": ["IncomeTaxExpenseBenefit"],
    "depreciation_and_amortization": ["DepreciationDepletionAndAmortization"],
    "capital_expenditure": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "cash_and_equivalents": ["CashAndCashEquivalentsAtCarryingValue"],
    "total_debt": [
        "DebtAndCapitalLeaseObligations",
        "DebtLongtermAndShorttermCombinedAmount",
        "LongTermDebtAndCapitalLeaseObligations",
        "LongTermDebt",
    ],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
}


def find_annual_fact(year, possible_tags):
    """Find a number from the 10-K for Adobe's own fiscal year."""
    for tag in possible_tags:
        facts = sec_data["facts"]["us-gaap"].get(tag, {}).get("units", {}).get("USD", [])
        matches = []
        for fact in facts:
            if fact.get("form") != "10-K" or fact.get("fy") != year:
                continue
            if not fact.get("end", "").startswith(str(year)):
                continue
            if "start" in fact:
                days = (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days
                if days < 300:  # Exclude shorter periods from annual flow items.
                    continue
            matches.append(fact)
        if matches:
            latest = max(matches, key=lambda fact: (fact["end"], fact["filed"]))
            return tag, latest
    return None, None


rows = []
for year in range(2021, 2026):
    for name, possible_tags in tags.items():
        tag, fact = find_annual_fact(year, possible_tags)
        if fact is None:
            print(f"Missing: {year} {name}")
            continue
        rows.append({
            "fiscal_year": year,
            "line_item": name,
            "tag": tag,
            "value": fact["val"],
            "form": fact["form"],
            "period_end": fact["end"],
            "filed": fact["filed"],
            "accession_number": fact["accn"],
        })

history = pd.DataFrame(rows)
history.to_csv(processed_folder / "adbe_sec_historical_long.csv", index=False)
table = history.pivot(index="fiscal_year", columns="line_item", values="value").reset_index()
table.columns.name = None
table.to_csv(processed_folder / "adbe_sec_historical_wide.csv", index=False)

info = yf.Ticker("ADBE").get_info()
market_data = {
    "ticker": "ADBE",
    "current_price": info.get("currentPrice"),
    "previous_close": info.get("previousClose"),
    "market_cap": info.get("marketCap"),
    "beta": info.get("beta"),
    "shares_outstanding": info.get("sharesOutstanding"),
    "currency": info.get("currency"),
    "source": "Yahoo Finance via yfinance",
}
(raw_folder / "adbe_yfinance_market_data.json").write_text(
    json.dumps(market_data, indent=2), encoding="utf-8"
)

print(table.to_string(index=False))
print("\nYahoo Finance snapshot:", market_data)
