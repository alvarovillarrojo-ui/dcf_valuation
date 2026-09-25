"""Download the SEC accounts and market snapshot needed for one DCF run."""

import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf


PROJECT = Path(__file__).resolve().parent.parent
SEC_HEADERS = {"User-Agent": os.environ.get(
    "SEC_USER_AGENT", "Adobe DCF learning project contact@example.com"
)}
TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "operating_income": ["OperatingIncomeLoss"],
    "income_tax_expense": ["IncomeTaxExpenseBenefit"],
    "pretax_income": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"],
    "interest_expense": ["InterestExpenseNonoperating", "InterestExpense"],
    "capital_expenditure": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "cash_and_equivalents": ["CashAndCashEquivalentsAtCarryingValue"],
    "short_term_investments": ["ShortTermInvestments"],
    "long_term_debt": ["LongTermDebtAndCapitalLeaseObligations", "LongTermDebt"],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "current_debt": ["DebtCurrent", "LongTermDebtCurrent"],
}
DA_COMBINED = ["DepreciationDepletionAndAmortization"]


def normalize_ticker(ticker):
    ticker = ticker.strip().upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}", ticker):
        raise ValueError("Enter a valid US ticker, such as ADBE or MSFT.")
    return ticker


def sec_json(url):
    response = requests.get(url, headers=SEC_HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()


def lookup_company(ticker, ticker_list):
    for company in ticker_list.values():
        if company["ticker"].upper() == ticker:
            return str(company["cik_str"]).zfill(10), company["title"]
    raise ValueError(f"{ticker} is not in the SEC's US company ticker list.")


def find_fact(gaap, tags, unit, accession, end, duration=None):
    """Return one fact from one filing; duration is 'annual' or 'quarter'."""
    for tag in tags:
        facts = gaap.get(tag, {}).get("units", {}).get(unit, [])
        matches = []
        for fact in facts:
            if fact.get("accn") != accession or fact.get("end") != end:
                continue
            if duration:
                if "start" not in fact:
                    continue
                days = (date.fromisoformat(end) - date.fromisoformat(fact["start"])).days
                if duration == "annual" and not 300 <= days <= 400:
                    continue
                if duration == "quarter" and not 75 <= days <= 115:
                    continue
            elif "start" in fact:
                continue
            matches.append(fact)
        if matches:
            return tag, matches[0]
    return None, None


def required_fact(gaap, name, tags, unit, accession, end, duration=None):
    tag, fact = find_fact(gaap, tags, unit, accession, end, duration)
    if fact is None:
        raise ValueError(f"SEC filing {accession} ({end}) has no supported {name} fact. No valuation was created.")
    return tag, fact


def annual_filings(gaap):
    """Choose the latest filing for each of the five most recent fiscal years."""
    candidates = []
    for tag in TAGS["revenue"]:
        for fact in gaap.get(tag, {}).get("units", {}).get("USD", []):
            if fact.get("form") != "10-K" or fact.get("fp") != "FY":
                continue
            if fact.get("fy") != int(fact["end"][:4]) or "start" not in fact:
                continue
            days = (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days
            if 300 <= days <= 400:
                candidates.append(fact)
    years = sorted({fact["fy"] for fact in candidates})[-5:]
    if len(years) < 5:
        raise ValueError("The SEC has fewer than five supported annual filings for this ticker.")
    return [max((fact for fact in candidates if fact["fy"] == year),
                key=lambda fact: (fact["end"], fact["filed"])) for year in years]


def build_history(sec_data, ticker):
    gaap = sec_data["facts"]["us-gaap"]
    rows = []
    wide_rows = []
    for filing in annual_filings(gaap):
        year, end, accn = filing["fy"], filing["end"], filing["accn"]
        row = {"fiscal_year": year}

        def record(name, tag, fact):
            row[name] = fact["val"]
            rows.append({"fiscal_year": year, "line_item": name, "tag": tag,
                         "value": fact["val"], "form": fact["form"], "period_end": end,
                         "filed": fact["filed"], "accession_number": accn})

        for name, tags in TAGS.items():
            duration = "annual" if name in {
                "revenue", "operating_income", "income_tax_expense", "pretax_income",
                "interest_expense", "capital_expenditure"
            } else None
            tag, fact = find_fact(gaap, tags, "USD", accn, end, duration)
            if fact is None and ticker == "ADBE" and year == 2021 and name == "current_debt":
                # Adobe's FY2021 10-K balance sheet has no current-debt line.
                row[name] = 0
                rows.append({"fiscal_year": year, "line_item": name,
                             "tag": "none: verified FY2021 10-K balance sheet", "value": 0,
                             "form": "10-K", "period_end": end, "filed": filing["filed"],
                             "accession_number": accn})
            elif fact is None:
                raise ValueError(f"SEC filing {accn} ({end}) has no supported {name} fact. No valuation was created.")
            else:
                record(name, tag, fact)

        tag, fact = find_fact(gaap, DA_COMBINED, "USD", accn, end, "annual")
        if fact is not None:
            record("depreciation_and_amortization", tag, fact)
        else:
            dep_tag, dep = required_fact(gaap, "depreciation", ["Depreciation"], "USD", accn, end, "annual")
            amort_tag, amort = required_fact(gaap, "amortization", ["AmortizationOfIntangibleAssets"], "USD", accn, end, "annual")
            record("depreciation", dep_tag, dep)
            record("amortization", amort_tag, amort)
            row["depreciation_and_amortization"] = dep["val"] + amort["val"]
        row["total_debt"] = row["long_term_debt"] + row["current_debt"]
        wide_rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(wide_rows)


def latest_balance(sec_data):
    gaap = sec_data["facts"]["us-gaap"]
    cash_facts = gaap.get("CashAndCashEquivalentsAtCarryingValue", {}).get("units", {}).get("USD", [])
    candidates = [fact for fact in cash_facts if fact.get("form") in {"10-K", "10-Q"}
                  and "start" not in fact and fact.get("filed")]
    if not candidates:
        raise ValueError("No 10-K or 10-Q balance sheet found at the SEC.")
    filing = max(candidates, key=lambda fact: (fact["end"], fact["filed"]))
    end, accn = filing["end"], filing["accn"]

    def value(name, tags, unit="USD", duration=None):
        return required_fact(gaap, name, tags, unit, accn, end, duration)[1]["val"]

    balance = {
        "period_end": end, "filed": filing["filed"], "form": filing["form"],
        "accession_number": accn,
        "cash": value("cash", TAGS["cash_and_equivalents"]),
        "short_term_investments": value("short-term investments", TAGS["short_term_investments"]),
        "long_term_debt": value("long-term debt", TAGS["long_term_debt"]),
        "current_debt": value("current debt", TAGS["current_debt"]),
        "diluted_shares": value("diluted shares", ["WeightedAverageNumberOfDilutedSharesOutstanding"],
                                "shares", "annual" if filing["form"] == "10-K" else "quarter"),
    }
    balance["total_debt"] = balance["long_term_debt"] + balance["current_debt"]
    return balance


def collect_company(ticker, run_dir):
    ticker = normalize_ticker(ticker)
    ticker_list = sec_json("https://www.sec.gov/files/company_tickers.json")
    cik, company = lookup_company(ticker, ticker_list)
    sec_data = sec_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json")
    history_long, history_wide = build_history(sec_data, ticker)
    balance = latest_balance(sec_data)

    yf.set_tz_cache_location(str(PROJECT / ".yfinance-cache"))
    try:
        info = yf.Ticker(ticker).get_info()
    except Exception as error:
        raise ValueError(f"Yahoo Finance data is unavailable for {ticker}: {error}") from error
    if info.get("sector") == "Financial Services":
        raise ValueError("This simple industrial-company FCFF model does not support financial companies.")
    if not info.get("regularMarketTime"):
        raise ValueError(f"Yahoo Finance has no dated market quote for {ticker}.")
    market = {
        "ticker": ticker,
        "price_as_of_utc": datetime.fromtimestamp(info["regularMarketTime"], timezone.utc).isoformat(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "previous_close": info.get("previousClose"),
        "market_cap": info.get("marketCap"),
        "beta": info.get("beta"),
        "shares_outstanding": info.get("sharesOutstanding"),
        "currency": info.get("currency"),
        "source": "Yahoo Finance via yfinance",
    }
    if market["currency"] != "USD":
        raise ValueError("The market quote is not USD; it cannot be combined with USD SEC figures.")
    for field in ("current_price", "market_cap", "beta"):
        if market[field] is None or float(market[field]) <= 0:
            raise ValueError(f"Yahoo Finance has no usable {field} for {ticker}.")

    raw = run_dir / "data" / "raw"
    processed = run_dir / "data" / "processed"
    raw.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    (raw / f"{ticker.lower()}_sec_companyfacts.json").write_text(json.dumps(sec_data, indent=2), encoding="utf-8")
    (raw / f"{ticker.lower()}_yfinance_market_data.json").write_text(json.dumps(market, indent=2), encoding="utf-8")
    history_long.to_csv(processed / f"{ticker.lower()}_sec_historical_long.csv", index=False)
    history_wide.to_csv(processed / f"{ticker.lower()}_sec_historical_wide.csv", index=False)
    (processed / f"{ticker.lower()}_latest_quarter.json").write_text(json.dumps(balance, indent=2), encoding="utf-8")
    (run_dir / "data" / "company.json").write_text(json.dumps({"ticker": ticker, "company": company, "cik": cik}, indent=2), encoding="utf-8")
    return history_wide, market, balance


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Download one ticker's SEC and market data")
    parser.add_argument("ticker", help="US stock ticker")
    args = parser.parse_args()
    collect_company(args.ticker, PROJECT / "runs" / normalize_ticker(args.ticker))
