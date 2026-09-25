"""Collect Day 1 data for the Adobe DCF valuation project.

The script keeps the process simple:
1. download Adobe's SEC Company Facts JSON;
2. extract a few historical financial statement items;
3. download basic Yahoo Finance market information;
4. save raw and processed files in the data folder.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import requests
import yfinance as yf


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

ADOBE_CIK = "0000796343"
ADOBE_TICKER = "ADBE"
SEC_COMPANY_FACTS_URL = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ADOBE_CIK}.json"

# The SEC asks automated tools to identify themselves. Replace the email if you
# want to run this as your own published research project.
SEC_HEADERS = {
    "User-Agent": "adobe-dcf-valuation learning project contact@example.com"
}


def download_sec_company_facts() -> dict[str, Any]:
    """Download Adobe's Company Facts file from SEC EDGAR."""
    response = requests.get(SEC_COMPANY_FACTS_URL, headers=SEC_HEADERS, timeout=30)
    response.raise_for_status()
    data = response.json()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    output_path = RAW_DIR / "adbe_sec_companyfacts.json"
    output_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def get_usd_facts(company_facts: dict[str, Any], tag: str) -> list[dict[str, Any]]:
    """Return SEC facts for one US-GAAP tag reported in U.S. dollars."""
    us_gaap = company_facts["facts"]["us-gaap"]
    tag_data = us_gaap.get(tag, {})
    return tag_data.get("units", {}).get("USD", [])


def annual_facts(company_facts: dict[str, Any], tag: str) -> pd.DataFrame:
    """Build a small table of annual 10-K values for one SEC financial tag."""
    rows = []
    for fact in get_usd_facts(company_facts, tag):
        if fact.get("form") != "10-K" or "fy" not in fact:
            continue
        rows.append(
            {
                "fiscal_year": int(fact["fy"]),
                "tag": tag,
                "value": fact.get("val"),
                "filed": fact.get("filed"),
                "period_end": fact.get("end"),
                "accession_number": fact.get("accn"),
                "form": fact.get("form"),
                "frame": fact.get("frame"),
            }
        )

    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame

    # If there are repeated values for a year, keep the latest filing date.
    frame = frame.sort_values(["fiscal_year", "filed"]).drop_duplicates(
        subset=["fiscal_year", "tag"], keep="last"
    )
    return frame.sort_values("fiscal_year")


def annual_facts_with_fallbacks(
    company_facts: dict[str, Any], candidate_tags: list[str]
) -> pd.DataFrame:
    """Return annual facts, filling missing years from fallback SEC tags."""
    tables = []
    for priority, tag in enumerate(candidate_tags):
        table = annual_facts(company_facts, tag)
        if table.empty:
            continue
        table["tag_priority"] = priority
        tables.append(table)

    if not tables:
        return pd.DataFrame()

    combined = pd.concat(tables, ignore_index=True)
    combined = combined.sort_values(["fiscal_year", "tag_priority", "filed"])
    combined = combined.drop_duplicates(subset=["fiscal_year"], keep="first")
    return combined.drop(columns=["tag_priority"]).sort_values("fiscal_year")


def build_historical_dataset(company_facts: dict[str, Any]) -> pd.DataFrame:
    """Create a simple annual dataset for the first historical DCF inputs."""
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

    tables = []
    for label, candidate_tags in tags.items():
        table = annual_facts_with_fallbacks(company_facts, candidate_tags)
        if table.empty:
            continue
        table["line_item"] = label
        tables.append(table)

    if not tables:
        raise ValueError("No annual SEC facts were found for the selected tags.")

    combined = pd.concat(tables, ignore_index=True)
    latest_years = sorted(combined["fiscal_year"].dropna().unique())[-5:]
    combined = combined[combined["fiscal_year"].isin(latest_years)]

    wide = combined.pivot_table(
        index="fiscal_year",
        columns="line_item",
        values="value",
        aggfunc="first",
    ).reset_index()
    wide.columns.name = None

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    combined.to_csv(PROCESSED_DIR / "adbe_sec_historical_long.csv", index=False)
    wide.to_csv(PROCESSED_DIR / "adbe_sec_historical_wide.csv", index=False)
    return wide


def download_yahoo_market_data() -> dict[str, Any]:
    """Download basic market information from Yahoo Finance through yfinance."""
    ticker = yf.Ticker(ADOBE_TICKER)
    info = ticker.get_info()

    selected = {
        "ticker": ADOBE_TICKER,
        "current_price": info.get("currentPrice"),
        "previous_close": info.get("previousClose"),
        "market_cap": info.get("marketCap"),
        "beta": info.get("beta"),
        "shares_outstanding": info.get("sharesOutstanding"),
        "currency": info.get("currency"),
        "source": "Yahoo Finance via yfinance",
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / "adbe_yfinance_market_data.json").write_text(
        json.dumps(selected, indent=2), encoding="utf-8"
    )
    return selected


def main() -> None:
    company_facts = download_sec_company_facts()
    historical = build_historical_dataset(company_facts)
    market_data = download_yahoo_market_data()

    print("Adobe CIK:", ADOBE_CIK)
    print("Historical SEC dataset:")
    print(historical.to_string(index=False))
    print("Yahoo Finance market data:")
    print(json.dumps(market_data, indent=2))


if __name__ == "__main__":
    main()
