"""Ask for a ticker, collect its data, and run the complete DCF."""

import argparse
import csv
import io
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

from data_loader import PROJECT, collect_company, normalize_ticker
from dcf import main as run_dcf


def treasury_rate(market_date):
    """Get the latest published 10-year rate on or before the quote date."""
    quote_date = date.fromisoformat(market_date[:10])
    for month_date in (quote_date, quote_date.replace(day=1) - timedelta(days=1)):
        month = month_date.strftime("%Y%m")
        url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
               f"daily-treasury-rates.csv/all/{month}?_format=csv&"
               f"field_tdr_date_value_month={month}&page=&type=daily_treasury_yield_curve")
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        values = []
        for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff"))):
            try:
                observed = datetime.strptime(row["Date"], "%m/%d/%Y").date()
                rate = float(row["10 Yr"].strip().replace("%", "")) / 100
            except (KeyError, ValueError, AttributeError):
                continue
            if observed <= quote_date:
                values.append((observed, rate))
        if values:
            observed, rate = max(values)
            return rate, observed.isoformat(), url
    raise ValueError(f"No published Treasury 10-year rate on or before {quote_date}.")


def derive_assumptions(history, risk_free_rate, risk_free_date, risk_free_source):
    """Use recent company ratios; the terminal rate and ERP remain judgment calls."""
    history = history.sort_values("fiscal_year").copy()
    history["growth"] = history["revenue"].pct_change()
    history["ebit_margin"] = history["operating_income"] / history["revenue"]
    history["tax_rate"] = history["income_tax_expense"] / history["pretax_income"]
    history["da_ratio"] = history["depreciation_and_amortization"] / history["revenue"]
    history["capex_ratio"] = history["capital_expenditure"] / history["revenue"]
    history["nwc_ratio"] = (
        history["current_assets"] - history["cash_and_equivalents"]
        - history["short_term_investments"] - history["current_liabilities"]
        + history["current_debt"]
    ) / history["revenue"]
    recent = history.tail(3)
    medians = {name: float(recent[name].median()) for name in
               ("growth", "ebit_margin", "tax_rate", "da_ratio", "capex_ratio", "nwc_ratio")}
    if recent.isna().any().any() or not 0 < medians["ebit_margin"] < 1:
        raise ValueError("Recent SEC results do not support a positive-margin DCF forecast.")
    if not 0 <= medians["tax_rate"] < 0.6:
        raise ValueError("The recent effective tax rate is outside this model's supported range.")
    if not 0 <= medians["da_ratio"] < 1 or not 0 <= medians["capex_ratio"] < 1:
        raise ValueError("Recent depreciation or capital spending is outside this model's supported range.")
    initial_growth = max(-0.05, min(0.25, medians["growth"]))
    growth = [max(-0.05, round(initial_growth - 0.01 * year, 4)) for year in range(5)]
    return {
        "revenue_growth": growth,
        "ebit_margin": round(medians["ebit_margin"], 4),
        "tax_rate": round(medians["tax_rate"], 4),
        "depreciation_percent_revenue": round(medians["da_ratio"], 4),
        "capex_percent_revenue": round(medians["capex_ratio"], 4),
        "nwc_percent_revenue": round(medians["nwc_ratio"], 4),
        "risk_free_rate": risk_free_rate,
        "risk_free_date": risk_free_date,
        "risk_free_source": risk_free_source,
        "equity_risk_premium": 0.05,
        "terminal_growth_rate": 0.025,
        "method": "Median of last three annual ratios; revenue growth capped at -5% to 25% and tapers one percentage point per year. ERP and terminal growth are illustrative analyst assumptions.",
    }


def run(ticker):
    ticker = normalize_ticker(ticker)
    run_dir = PROJECT / "runs" / ticker
    history, market, _ = collect_company(ticker, run_dir)
    rate, observed, source = treasury_rate(market["price_as_of_utc"])
    assumptions = derive_assumptions(history, rate, observed, source)
    folder = run_dir / "data" / "assumptions"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "base_case.json").write_text(json.dumps(assumptions, indent=2), encoding="utf-8")
    run_dcf(run_dir, ticker)
    return run_dir


def main():
    parser = argparse.ArgumentParser(description="Run a five-year SEC-based DCF for a US ticker")
    parser.add_argument("--ticker", help="Skip the interactive ticker prompt")
    args = parser.parse_args()
    try:
        ticker = args.ticker if args.ticker is not None else input("Ticker: ")
        run(ticker)
    except (ValueError, KeyError, requests.RequestException) as error:
        parser.exit(1, f"Could not value ticker: {error}\n")


if __name__ == "__main__":
    main()
