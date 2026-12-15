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
    "live-asof": ("As of 1 August 2025, what was AAPL’s latest reported quarterly revenue?",
                  "quarter", ("revenue",)),
}
FIELDS = {
    "operating_revenue": ("income_stmt", "Operating Revenue"),
    "revenue": ("income_stmt", "Total Revenue"),
    "net_income": ("income_stmt", "Net Income"),
    "operating_cash_flow": ("cashflow", "Operating Cash Flow"),
}


def fetch(case: str, ticker: str) -> dict:
    question, period_type, metrics = QUESTIONS[case]
    request = {"ticker": ticker, "question": question.replace("AAPL", ticker), "period_type": period_type,
               "metrics": list(metrics)}
    result = {
        "request": request, "data_mode": "live_yahoo_finance",
        "source": "Yahoo Finance via yfinance",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "evidence": [],
        "scope": "Provider snapshot and field alignment. No independent filing verification.",
    }
    if case == "live-asof":
        return {**result, "verdict": "insufficient_evidence",
                "checks": {"filing_available_on_requested_date": "missing"},
                "reason": "This adapter retrieves current snapshots, which cannot establish filing availability as of a past date."}
    stock = yf.Ticker(ticker)
    encoded = quote(ticker, safe="")
    try:
        currency = stock.get_info().get("financialCurrency")
    except Exception:
        currency = None
    tables = {}
    checks = {}
    for metric in metrics:
        attribute, field = FIELDS[metric]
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
        result["evidence"].append({
            "ticker": ticker, "metric": metric, "provider_field": field,
            "provider_table": attribute, "period_type": period_type,
            "period_end": latest.date().isoformat(),
            "currency": currency, "currency_basis": "Yahoo Finance financialCurrency",
            "value": int(value),
            "source_url": f"https://finance.yahoo.com/quote/{encoded}/financials/"
                          if attribute.endswith("income_stmt")
                          else f"https://finance.yahoo.com/quote/{encoded}/cash-flow/",
        })
        checks[metric] = "pass"
    dates = {row["period_end"] for row in result["evidence"]}
    aligned = len(dates) <= 1
    if not aligned:
        checks["period_alignment"] = "mismatch"
    all_present = len(result["evidence"]) == len(metrics)
    if result["evidence"] and not currency:
        checks["reporting_currency"] = "missing"
        all_present = False
    result["checks"] = checks
    result["verdict"] = "verified" if all_present and aligned else "insufficient_evidence"
    if not all_present or not aligned:
        result["reason"] = "The current snapshot does not support a complete, aligned answer."
    return result
