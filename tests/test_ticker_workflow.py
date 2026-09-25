"""Check ticker input, SEC fact selection, and forecast assumptions."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data_loader import build_history, lookup_company, normalize_ticker, required_fact
from run_valuation import derive_assumptions


def fact(value, tag_year=2025, unit="USD"):
    return {"start": f"{tag_year-1}-01-01", "end": f"{tag_year}-01-01", "val": value,
            "accn": "sample", "fy": tag_year, "fp": "FY", "form": "10-K", "filed": "2025-02-01"}


class TickerWorkflowTests(unittest.TestCase):
    def test_ticker_is_normalized_and_rejects_invalid_input(self):
        self.assertEqual(normalize_ticker(" msft "), "MSFT")
        with self.assertRaises(ValueError):
            normalize_ticker("bad/ticker")

    def test_unknown_ticker_has_clear_error(self):
        listing = {"0": {"ticker": "MSFT", "cik_str": 789019, "title": "MICROSOFT CORP"}}
        self.assertEqual(lookup_company("MSFT", listing), ("0000789019", "MICROSOFT CORP"))
        with self.assertRaisesRegex(ValueError, "not in the SEC"):
            lookup_company("UNKNOWN", listing)

    def test_missing_required_fact_is_not_replaced_with_zero(self):
        with self.assertRaisesRegex(ValueError, "no supported current debt fact"):
            required_fact({}, "current debt", ["DebtCurrent"], "USD", "sample", "2025-01-01")

    def test_separate_depreciation_and_amortization_are_added(self):
        from data_loader import TAGS
        gaap = {}
        for name, tags in TAGS.items():
            value = 10 if name != "revenue" else 100
            entry = fact(value)
            if name not in {"revenue", "operating_income", "income_tax_expense",
                            "pretax_income", "interest_expense", "capital_expenditure"}:
                entry.pop("start")
            gaap[tags[0]] = {"units": {"USD": [entry]}}
        gaap["Depreciation"] = {"units": {"USD": [fact(7)]}}
        gaap["AmortizationOfIntangibleAssets"] = {"units": {"USD": [fact(3)]}}
        # Supply five annual periods, all with the same simple figures.
        for tag_data in gaap.values():
            original = tag_data["units"]["USD"][0]
            tag_data["units"]["USD"] = []
            for year in range(2021, 2026):
                item = dict(original, fy=year, end=f"{year}-01-01", filed=f"{year}-02-01")
                if "start" in item:
                    item["start"] = f"{year-1}-01-01"
                item["accn"] = f"sample-{year}"
                tag_data["units"]["USD"].append(item)
        long, wide = build_history({"facts": {"us-gaap": gaap}}, "MSFT")
        self.assertEqual(wide.iloc[-1]["depreciation_and_amortization"], 10)
        self.assertEqual(set(long["line_item"]) & {"depreciation", "amortization"},
                         {"depreciation", "amortization"})

    def test_assumptions_follow_company_history(self):
        history = pd.DataFrame({
            "fiscal_year": [2021, 2022, 2023, 2024, 2025],
            "revenue": [80, 90, 100, 110, 120],
            "operating_income": [20, 22, 25, 27, 30],
            "income_tax_expense": [4, 4, 5, 5, 6],
            "pretax_income": [20, 22, 25, 27, 30],
            "depreciation_and_amortization": [4, 4, 5, 5, 6],
            "capital_expenditure": [3, 3, 4, 4, 5],
            "current_assets": [30, 31, 32, 33, 34],
            "cash_and_equivalents": [10, 10, 10, 10, 10],
            "short_term_investments": [5, 5, 5, 5, 5],
            "current_liabilities": [20, 20, 20, 20, 20],
            "current_debt": [2, 2, 2, 2, 2],
        })
        result = derive_assumptions(history, 0.05, "2026-09-24", "test source")
        self.assertEqual(len(result["revenue_growth"]), 5)
        self.assertEqual(result["risk_free_rate"], 0.05)
        self.assertEqual(result["ebit_margin"], 0.25)
        self.assertGreater(result["revenue_growth"][0], result["revenue_growth"][-1])


if __name__ == "__main__":
    unittest.main()
