"""Small checks for the valuation formulas."""

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dcf import calculate_wacc, free_cash_flow, value_forecast


class DcfTests(unittest.TestCase):
    def test_free_cash_flow(self):
        # 100 of EBIT, 20% tax, 10 D&A, 5 CapEx, 3 increase in NWC.
        self.assertEqual(free_cash_flow(100, 0.20, 10, 5, 3), 82)

    def test_wacc_uses_after_tax_debt_cost(self):
        result = calculate_wacc(80, 20, 0.10, 0.05, 0.20)
        self.assertAlmostEqual(result, 0.088)

    def test_enterprise_to_equity_bridge(self):
        forecast = pd.DataFrame({"period": [1, 2], "fcff": [100, 110]})
        result = value_forecast(forecast, 0.10, 0.02, liquid_assets=20, debt=30, shares=10)
        pv_flows = 100 / 1.10 + 110 / 1.10**2
        pv_terminal = (110 * 1.02 / (0.10 - 0.02)) / 1.10**2
        self.assertAlmostEqual(result["enterprise_value"], pv_flows + pv_terminal)
        self.assertAlmostEqual(result["intrinsic_value_per_share"], (pv_flows + pv_terminal - 10) / 10)

    def test_terminal_growth_cannot_exceed_wacc(self):
        forecast = pd.DataFrame({"period": [1], "fcff": [100]})
        with self.assertRaises(ValueError):
            value_forecast(forecast, 0.03, 0.03, liquid_assets=0, debt=0, shares=10)


if __name__ == "__main__":
    unittest.main()
