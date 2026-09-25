"""Collect Adobe's annual SEC numbers and a Yahoo Finance snapshot."""

import json
from datetime import date, datetime, timezone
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
    "pretax_income": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"],
    "interest_expense": ["InterestExpenseNonoperating", "InterestExpense"],
    "depreciation_and_amortization": ["DepreciationDepletionAndAmortization"],
    "capital_expenditure": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "cash_and_equivalents": ["CashAndCashEquivalentsAtCarryingValue"],
    "short_term_investments": ["ShortTermInvestments"],
    "long_term_debt": ["LongTermDebtAndCapitalLeaseObligations", "LongTermDebt"],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "current_debt": ["DebtCurrent"],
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


revenue_facts = sec_data["facts"]["us-gaap"]["Revenues"]["units"]["USD"]
annual_years = sorted({
    fact["fy"] for fact in revenue_facts
    if fact.get("form") == "10-K" and str(fact.get("end", "")).startswith(str(fact.get("fy")))
})[-5:]

rows = []
for year in annual_years:
    for name, possible_tags in tags.items():
        tag, fact = find_annual_fact(year, possible_tags)
        if fact is None:
            if not (year == 2021 and name == "current_debt"):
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
required = [name for name in tags if name != "current_debt"]
if table[required].isna().any().any():
    raise ValueError("Some required annual SEC figures are missing.")
missing_debt_years = table.loc[table["current_debt"].isna(), "fiscal_year"].tolist()
if missing_debt_years and missing_debt_years != [2021]:
    raise ValueError(f"Current debt is missing for: {missing_debt_years}")
# The 2021 10-K balance sheet shows no debt under current liabilities.
table["current_debt"] = table["current_debt"].fillna(0)
table["total_debt"] = table["long_term_debt"] + table["current_debt"]
table.to_csv(processed_folder / "adbe_sec_historical_wide.csv", index=False)

# A recent 10-Q is useful for the cash, debt, and share count in today's valuation.
gaap = sec_data["facts"]["us-gaap"]
cash_facts = gaap["CashAndCashEquivalentsAtCarryingValue"]["units"]["USD"]
quarters = [fact for fact in cash_facts if fact.get("form") == "10-Q"]
latest_quarter = max(quarters, key=lambda fact: (fact["end"], fact["filed"]))


def quarter_value(tag, unit, three_months=False):
    facts = gaap[tag]["units"][unit]
    matches = [
        fact for fact in facts
        if fact.get("accn") == latest_quarter["accn"]
        and fact.get("end") == latest_quarter["end"]
    ]
    if three_months:
        matches = [
            fact for fact in matches
            if "start" in fact
            and 80 <= (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days <= 110
        ]
    if not matches:
        raise ValueError(f"Missing latest-quarter SEC value: {tag}")
    return matches[0]["val"]


latest_balance = {
    "period_end": latest_quarter["end"],
    "filed": latest_quarter["filed"],
    "form": "10-Q",
    "accession_number": latest_quarter["accn"],
    "cash": quarter_value("CashAndCashEquivalentsAtCarryingValue", "USD"),
    "short_term_investments": quarter_value("ShortTermInvestments", "USD"),
    "long_term_debt": quarter_value("LongTermDebt", "USD"),
    "current_debt": quarter_value("DebtCurrent", "USD"),
    "diluted_shares": quarter_value("WeightedAverageNumberOfDilutedSharesOutstanding", "shares", True),
}
latest_balance["total_debt"] = latest_balance["long_term_debt"] + latest_balance["current_debt"]
(processed_folder / "adbe_latest_quarter.json").write_text(
    json.dumps(latest_balance, indent=2), encoding="utf-8"
)

yf.set_tz_cache_location(str(project / ".yfinance-cache"))
info = yf.Ticker("ADBE").get_info()
market_data = {
    "ticker": "ADBE",
    "price_as_of_utc": datetime.fromtimestamp(info["regularMarketTime"], timezone.utc).isoformat(),
    "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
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
print("\nLatest SEC quarter:", latest_balance)
print("\nYahoo Finance snapshot:", market_data)
