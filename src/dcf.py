"""Build a simple five-year free-cash-flow valuation."""

import json
from pathlib import Path

import pandas as pd


project = Path(__file__).resolve().parent.parent


def free_cash_flow(ebit, tax_rate, depreciation, capex, change_nwc):
    """Cash available to all capital providers after operating investment."""
    return ebit * (1 - tax_rate) + depreciation - capex - change_nwc


def calculate_wacc(equity, debt, cost_equity, cost_debt, tax_rate):
    """Weight equity and after-tax debt costs by their financing amounts."""
    return (equity * cost_equity + debt * cost_debt * (1 - tax_rate)) / (equity + debt)


def value_forecast(forecast, discount_rate, terminal_growth, liquid_assets, debt, shares):
    """Discount five yearly cash flows plus the value after year five."""
    if discount_rate <= terminal_growth:
        raise ValueError("WACC must exceed terminal growth.")
    if shares <= 0:
        raise ValueError("Diluted shares must be positive.")

    pv_cash_flows = sum(
        float(row.fcff) / (1 + discount_rate) ** int(row.period)
        for row in forecast.itertuples()
    )
    last_fcff = float(forecast.iloc[-1]["fcff"])
    terminal_value = last_fcff * (1 + terminal_growth) / (discount_rate - terminal_growth)
    pv_terminal = terminal_value / (1 + discount_rate) ** len(forecast)
    enterprise_value = pv_cash_flows + pv_terminal
    equity_value = enterprise_value + liquid_assets - debt
    return {
        "pv_forecast_fcff": pv_cash_flows,
        "terminal_value": terminal_value,
        "pv_terminal_value": pv_terminal,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "intrinsic_value_per_share": equity_value / shares,
    }


def main(work_dir=None, ticker="ADBE"):
    import matplotlib.pyplot as plt

    work_dir = Path(work_dir) if work_dir else project
    ticker = ticker.upper()
    prefix = ticker.lower()
    output = work_dir / "output"
    output.mkdir(parents=True, exist_ok=True)
    history = pd.read_csv(work_dir / "data" / "processed" / f"{prefix}_sec_historical_wide.csv")
    market = json.loads((work_dir / "data" / "raw" / f"{prefix}_yfinance_market_data.json").read_text())
    quarter = json.loads((work_dir / "data" / "processed" / f"{prefix}_latest_quarter.json").read_text())
    assumptions = json.loads((work_dir / "data" / "assumptions" / "base_case.json").read_text())
    company_file = work_dir / "data" / "company.json"
    company_info = json.loads(company_file.read_text()) if company_file.exists() else {
        "company": "Adobe Inc.", "cik": "0000796343"
    }
    company = company_info["company"]
    cik = company_info["cik"]

    if len(assumptions["revenue_growth"]) != 5:
        raise ValueError("The forecast needs exactly five revenue growth rates.")
    if not 0 <= assumptions["tax_rate"] < 1:
        raise ValueError("The tax rate must be between 0 and 1.")
    if market["currency"] != "USD":
        raise ValueError("The market price must be in USD to match SEC data.")

    # NWC excludes financing items: cash, short-term investments, and current debt.
    history["revenue_growth"] = history["revenue"].pct_change()
    history["ebit_margin"] = history["operating_income"] / history["revenue"]
    history["effective_tax_rate"] = history["income_tax_expense"] / history["pretax_income"]
    history["depreciation_percent_revenue"] = history["depreciation_and_amortization"] / history["revenue"]
    history["capex_percent_revenue"] = history["capital_expenditure"] / history["revenue"]
    history["operating_nwc"] = (
        history["current_assets"] - history["cash_and_equivalents"]
        - history["short_term_investments"] - history["current_liabilities"]
        + history["current_debt"]
    )
    history["nwc_percent_revenue"] = history["operating_nwc"] / history["revenue"]
    history["change_nwc"] = history["operating_nwc"].diff()
    history["approx_fcff"] = (
        history["operating_income"] * (1 - history["effective_tax_rate"])
        + history["depreciation_and_amortization"]
        - history["capital_expenditure"] - history["change_nwc"]
    )
    history.to_csv(output / "historical_analysis.csv", index=False)

    forecast_rows = []
    revenue = float(history.iloc[-1]["revenue"])
    previous_nwc = float(history.iloc[-1]["operating_nwc"])
    first_year = int(history.iloc[-1]["fiscal_year"]) + 1
    for period, growth in enumerate(assumptions["revenue_growth"], start=1):
        revenue *= 1 + growth
        ebit = revenue * assumptions["ebit_margin"]
        nopat = ebit * (1 - assumptions["tax_rate"])
        depreciation = revenue * assumptions["depreciation_percent_revenue"]
        capex = revenue * assumptions["capex_percent_revenue"]
        nwc = revenue * assumptions["nwc_percent_revenue"]
        change_nwc = nwc - previous_nwc
        fcff = free_cash_flow(ebit, assumptions["tax_rate"], depreciation, capex, change_nwc)
        forecast_rows.append({
            "fiscal_year": first_year + period - 1,
            "period": period,
            "revenue_growth": growth,
            "revenue": revenue,
            "ebit_margin": assumptions["ebit_margin"],
            "ebit": ebit,
            "tax_rate": assumptions["tax_rate"],
            "nopat": nopat,
            "depreciation": depreciation,
            "capex": capex,
            "operating_nwc": nwc,
            "change_nwc": change_nwc,
            "fcff": fcff,
        })
        previous_nwc = nwc
    forecast = pd.DataFrame(forecast_rows)

    # Cost of debt is an accounting proxy using the last annual interest expense.
    interest_expense = float(history.iloc[-1]["interest_expense"])
    average_debt = float(history.tail(2)["total_debt"].mean())
    if average_debt <= 0:
        raise ValueError("Cost of debt cannot be estimated from the last two annual debt balances.")
    cost_debt = interest_expense / average_debt
    cost_equity = assumptions["risk_free_rate"] + float(market["beta"]) * assumptions["equity_risk_premium"]
    wacc = calculate_wacc(
        float(market["market_cap"]), float(quarter["total_debt"]),
        cost_equity, cost_debt, assumptions["tax_rate"],
    )
    forecast["pv_fcff"] = forecast["fcff"] / (1 + wacc) ** forecast["period"]
    forecast.to_csv(output / "forecast.csv", index=False)

    liquid_assets = quarter["cash"] + quarter["short_term_investments"]
    values = value_forecast(
        forecast, wacc, assumptions["terminal_growth_rate"],
        liquid_assets, quarter["total_debt"], quarter["diluted_shares"],
    )
    market_price = float(market["current_price"])
    upside = values["intrinsic_value_per_share"] / market_price - 1

    # Every cell reruns the same DCF using a different WACC and terminal growth.
    wacc_steps = [-0.02, -0.01, 0, 0.01, 0.02]
    growth_steps = [-0.01, -0.005, 0, 0.005, 0.01]
    sensitivity_rows = []
    for wacc_step in wacc_steps:
        row = {"wacc": wacc + wacc_step}
        for growth_step in growth_steps:
            growth = assumptions["terminal_growth_rate"] + growth_step
            row[f"{growth:.1%}"] = value_forecast(
                forecast, row["wacc"], growth,
                liquid_assets, quarter["total_debt"], quarter["diluted_shares"],
            )["intrinsic_value_per_share"]
        sensitivity_rows.append(row)
    sensitivity = pd.DataFrame(sensitivity_rows)
    sensitivity.to_csv(output / "sensitivity.csv", index=False)

    summary = {
        "company": company,
        "ticker": ticker,
        "currency": "USD",
        "market_price_date_utc": market["price_as_of_utc"],
        "latest_annual_year": int(history.iloc[-1]["fiscal_year"]),
        "latest_balance_sheet_date": quarter["period_end"],
        "market_price": market_price,
        "market_cap": float(market["market_cap"]),
        "beta": float(market["beta"]),
        "diluted_shares": quarter["diluted_shares"],
        "cash": quarter["cash"],
        "short_term_investments": quarter["short_term_investments"],
        "debt": quarter["total_debt"],
        "risk_free_rate": assumptions["risk_free_rate"],
        "equity_risk_premium": assumptions["equity_risk_premium"],
        "cost_equity": cost_equity,
        "cost_debt": cost_debt,
        "tax_rate": assumptions["tax_rate"],
        "wacc": wacc,
        "terminal_growth_rate": assumptions["terminal_growth_rate"],
        **values,
        "upside_downside": upside,
    }
    (output / "valuation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    billion = 1_000_000_000
    report = f"""# {company} ({ticker}) DCF valuation summary

- Market price date: {market['price_as_of_utc']}
- Latest annual baseline: fiscal {summary['latest_annual_year']}
- Latest balance sheet: {quarter['period_end']} ({quarter['form']}, filed {quarter['filed']})

| Calculation | Base case |
| --- | ---: |
| Market price | ${market_price:,.2f} |
| Risk-free rate | {assumptions['risk_free_rate']:.2%} |
| Beta | {market['beta']:.3f} |
| Equity risk premium (assumption) | {assumptions['equity_risk_premium']:.2%} |
| Cost of equity | {cost_equity:.2%} |
| Cost of debt (latest annual interest / average debt of last two years) | {cost_debt:.2%} |
| WACC | {wacc:.2%} |
| Terminal growth (assumption) | {assumptions['terminal_growth_rate']:.2%} |
| PV of forecast FCFF | ${values['pv_forecast_fcff']/billion:,.2f} billion |
| PV of terminal value | ${values['pv_terminal_value']/billion:,.2f} billion |
| Enterprise value | ${values['enterprise_value']/billion:,.2f} billion |
| Cash (latest filing) | ${quarter['cash']/billion:,.2f} billion |
| Short-term investments (latest filing) | ${quarter['short_term_investments']/billion:,.2f} billion |
| Debt (latest filing) | ${quarter['total_debt']/billion:,.2f} billion |
| Equity value | ${values['equity_value']/billion:,.2f} billion |
| Diluted shares (latest filing weighted average) | {quarter['diluted_shares']/1_000_000:,.1f} million |
| Intrinsic value per share | ${values['intrinsic_value_per_share']:,.2f} |
| Upside / downside | {upside:+.1%} |

- FCFF = EBIT x (1 - tax rate) + depreciation - CapEx - change in operating NWC.
- Enterprise value = PV of five forecast FCFFs + PV of terminal value.
- Equity value = enterprise value + cash + short-term investments - debt.

Sources: [SEC Company Facts](https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json), SEC {quarter['form']} accession {quarter['accession_number']}, [Yahoo Finance](https://finance.yahoo.com/quote/{ticker}/), [U.S. Treasury 10-year yield]({assumptions.get('risk_free_source', 'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/')}) (observed {assumptions.get('risk_free_date', 'see assumptions file')}).

This is an illustrative model. Forecast inputs and the equity risk premium are assumptions, not management guidance. The forecast starts from the latest annual results and does not separately model the months since then. See `data/assumptions/base_case.json` and `output/sensitivity.csv`.
"""
    (output / "valuation_summary.md").write_text(report, encoding="utf-8")

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    axes[0].bar(history["fiscal_year"], history["revenue"] / billion, color="#167d82")
    axes[0].set_ylabel("Revenue ($bn)")
    axes[1].plot(history["fiscal_year"], history["ebit_margin"] * 100, marker="o", color="#a85231")
    axes[1].set_ylabel("EBIT margin (%)")
    axes[1].set_xlabel("Fiscal year")
    fig.suptitle(f"{ticker} historical performance")
    fig.tight_layout()
    fig.savefig(output / "historical_performance.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    axes[0].bar(forecast["fiscal_year"], forecast["revenue"] / billion, color="#167d82")
    axes[0].set_ylabel("Revenue ($bn)")
    axes[1].bar(forecast["fiscal_year"], forecast["fcff"] / billion, color="#a85231")
    axes[1].set_ylabel("FCFF ($bn)")
    axes[1].set_xlabel("Fiscal year")
    fig.suptitle(f"{ticker} base-case forecast")
    fig.tight_layout()
    fig.savefig(output / "forecast.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    image = ax.imshow(sensitivity.drop(columns="wacc"), cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(5), sensitivity.columns[1:])
    ax.set_yticks(range(5), [f"{rate:.2%}" for rate in sensitivity["wacc"]])
    ax.set_xlabel("Terminal growth")
    ax.set_ylabel("WACC")
    ax.set_title("Intrinsic value per share ($)")
    for row in range(5):
        for col in range(5):
            amount = sensitivity.iloc[row, col + 1]
            color = "white" if image.norm(amount) > 0.55 else "#17252b"
            ax.text(col, row, f"${amount:.0f}", ha="center", va="center", color=color)
    ax.add_patch(plt.Rectangle((1.5, 1.5), 1, 1, fill=False, edgecolor="#b73b2e", linewidth=2.5))
    fig.colorbar(image, ax=ax, label="USD per share")
    fig.tight_layout()
    fig.savefig(output / "sensitivity.png", dpi=150)
    plt.close(fig)

    print(f"WACC: {wacc:.2%}")
    print(f"Intrinsic value: ${values['intrinsic_value_per_share']:.2f} per share")
    print(f"Market price: ${market_price:.2f}; upside/downside: {upside:+.1%}")
    print(f"Results saved in {output}")


if __name__ == "__main__":
    main()
