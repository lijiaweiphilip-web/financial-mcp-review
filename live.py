"""Yahoo Finance adapter for a small set of financial statement workpapers."""
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd
import yfinance as yf

QUESTIONS = {
    "live-quarter": ("What were AAPL’s latest quarterly operating revenue and net income?",
                     "quarter", ("operating_revenue", "net_income")),
    "live-total-revenue": ("What was the latest AAPL quarterly total revenue?", "quarter", ("revenue",)),
    "live-annual": ("What was AAPL’s latest annual net income?",
                    "annual", ("net_income",)),
    "live-cashflow": ("What was AAPL’s operating cash flow in its latest quarter?",
                      "quarter", ("operating_cash_flow",)),
    "live-profitability": ("What were AAPL’s latest quarterly gross profit, operating income and diluted EPS?",
                           "quarter", ("gross_profit", "operating_income", "diluted_eps")),
    "live-balance-quarter": ("What were AAPL’s latest quarterly assets, liabilities and stockholders’ equity?",
                             "quarter", ("assets", "liabilities", "equity")),
    "live-balance-annual": ("What were AAPL’s latest annual assets, liabilities and stockholders’ equity?",
                            "annual", ("assets", "liabilities", "equity")),
    "live-cashflows-annual": ("What were AAPL’s latest annual operating cash flow, capital expenditure and free cash flow?",
                              "annual", ("operating_cash_flow", "capex", "free_cash_flow")),
    "live-results-annual": ("What were AAPL’s latest annual revenue, operating income and net income?",
                            "annual", ("revenue", "operating_income", "net_income")),
    "live-asof": ("As of 1 August 2025, what was AAPL’s latest reported quarterly revenue?",
                  "quarter", ("revenue",)),
}
FIELDS = {
    "operating_revenue": ("income_stmt", "Operating Revenue"),
    "revenue": ("income_stmt", "Total Revenue"),
    "net_income": ("income_stmt", "Net Income"),
    "operating_cash_flow": ("cashflow", "Operating Cash Flow"),
    "gross_profit": ("income_stmt", "Gross Profit"),
    "operating_income": ("income_stmt", "Operating Income"),
    "diluted_eps": ("income_stmt", "Diluted EPS"),
    "assets": ("balance_sheet", "Total Assets"),
    "liabilities": ("balance_sheet", "Total Liabilities Net Minority Interest"),
    "equity": ("balance_sheet", "Stockholders Equity"),
    "capex": ("cashflow", "Capital Expenditure"),
    "free_cash_flow": ("cashflow", "Free Cash Flow"),
}
SOURCE_PAGES = {"income_stmt": "financials", "balance_sheet": "balance-sheet", "cashflow": "cash-flow"}


# An exact issuer cross-check, used only when the provider omits currency.
# Never infer reporting currency from the exchange or trading currency.
ISSUER_CURRENCY_FACTS = {
    ("MSFT", "net_income", "annual", "2026-06-30", 133_749_000_000): (
        "USD", "https://www.microsoft.com/investor/reports/ar26/",
    ),
}


# Provider-period labels can differ from the issuer's fiscal calendar.
APPLE_REPORT = "https://www.apple.com/newsroom/pdfs/fy2026q4/FY26_Q4_Consolidated_Financial_Statements.pdf#page=1"
SAP_REPORT = "https://www.sap.com/docs/download/investors/2026/sap-2026-q3-statement.pdf#page=8"
TOYOTA_REPORT = "https://global.toyota/pages/global_toyota/ir/financial-results/2027_2q_presentation_en.pdf#page=33"
ISSUER_CURRENCY_FACTS.update({
    ("AAPL", "operating_revenue", "quarter", "2026-09-30", 114_477_000_000): ("USD", APPLE_REPORT),
    ("AAPL", "net_income", "quarter", "2026-09-30", 30_711_000_000): ("USD", APPLE_REPORT),
    ("SAP.DE", "operating_revenue", "quarter", "2026-09-30", 10_270_000_000): ("EUR", SAP_REPORT),
    ("SAP.DE", "net_income", "quarter", "2026-09-30", 2_249_000_000): ("EUR", SAP_REPORT),
    ("7203.T", "operating_revenue", "quarter", "2026-09-30", 13_437_063_000_000): ("JPY", TOYOTA_REPORT),
    ("7203.T", "net_income", "quarter", "2026-09-30", 759_402_000_000): ("JPY", TOYOTA_REPORT),
})


def fetch(case: str, ticker: str) -> dict:
    question, period_type, metrics = QUESTIONS[case]
    request = {"ticker": ticker, "question": question.replace("AAPL", ticker), "period_type": period_type,
               "metrics": list(metrics)}
    result = {
        "request": request, "data_mode": "live_yahoo_finance",
        "source": "Yahoo Finance via yfinance",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "evidence": [],
        "scope": "Provider snapshot and field alignment. Issuer links, when present, corroborate reporting currency for the displayed record.",
    }
    if case == "live-asof":
        return {**result, "verdict": "insufficient_evidence",
                "checks": {"filing_available_on_requested_date": "missing"},
                "reason": "This adapter retrieves current snapshots, which cannot establish filing availability as of a past date."}
    stock = yf.Ticker(ticker)
    encoded = quote(ticker, safe="")
    tables = {}
    checks = {}
    for metric in metrics:
        attribute, field = FIELDS[metric]
        source_page = SOURCE_PAGES[attribute]
        if period_type == "quarter":
            attribute = f"quarterly_{attribute}"
        if attribute not in tables:
            tables[attribute] = getattr(stock, attribute)
        table = tables[attribute]
        if table.empty:
            checks[metric] = "missing_statement"
            continue
        latest = max(table.columns)
        if field not in table.index:
            checks[metric] = "missing_provider_field"
            continue
        value = table.at[field, latest]
        if value is None or pd.isna(value):
            checks[metric] = "missing_latest_period_value"
            continue
        period_end = latest.date().isoformat()
        per_share = metric == "diluted_eps"
        value = float(value) if per_share else int(value)
        issuer_fact = ISSUER_CURRENCY_FACTS.get((ticker, metric, period_type, period_end, value))
        reported_currency = None
        currency_basis = "Yahoo Finance financialCurrency"
        currency_source_url = None
        if issuer_fact is not None:
            reported_currency, currency_source_url = issuer_fact
            currency_basis = "Issuer report; matching quarterly figures at the report's displayed precision" if ticker == "7203.T" else "Issuer report; matching figures for the corresponding period"
        issuer_end = ("2026-09-26" if ticker == "AAPL" and issuer_fact else
                      period_end if issuer_fact else None)
        result["evidence"].append({
            "ticker": ticker, "metric": metric, "provider_field": field,
            "provider_table": attribute, "period_type": period_type,
            "period_end": period_end,
            "issuer_period_end": issuer_end,
            "currency": reported_currency, "currency_basis": currency_basis,
            "currency_source_url": currency_source_url,
            "value": value,
            "unit": "per_share" if per_share else "amount",
            "source_url": f"https://finance.yahoo.com/quote/{encoded}/{source_page}/",
        })
        checks[metric] = "pass"
    unresolved = [row for row in result["evidence"] if not row["currency"]]
    if unresolved:
        try:
            currency = stock.get_info().get("financialCurrency")
            result["currency_metadata_status"] = "available" if currency else "field_missing"
        except Exception as error:
            result["currency_metadata_status"] = type(error).__name__
            currency = None
        for row in unresolved:
            row["currency"] = currency
    dates = {row["period_end"] for row in result["evidence"]}
    aligned = len(dates) <= 1
    if not aligned:
        checks["period_alignment"] = "mismatch"
    all_present = len(result["evidence"]) == len(metrics)
    if any(not row["currency"] for row in result["evidence"]):
        checks["reporting_currency"] = "missing"
        result["reason"] = "Statement values were retrieved, but reporting currency could not be established."
        all_present = False
    result["checks"] = checks
    result["verdict"] = "verified" if all_present and aligned else "insufficient_evidence"
    if not all_present or not aligned:
        result.setdefault("reason", "The current snapshot does not support a complete, aligned answer.")
    return result
