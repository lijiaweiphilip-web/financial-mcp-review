"""Read-only MCP replay and a review workpaper for one financial example."""
import asyncio
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlsplit

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
try:
    from mcp.server import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer

from live import QUESTIONS, fetch

ROOT = Path(__file__).resolve().parent
QUERY_SLOTS = BoundedSemaphore(3)
server = MCPServer("Financial MCP Review")
QUESTION = {
    "ticker": "AAPL", "metric": "net_income", "period_type": "quarter",
    "period_end": "2025-09-30", "unit": "USD",
}
# Synthetic values illustrate an observed error pattern, not company filings.
RECORDS = [
    {**QUESTION, "id": "annual-1", "period_type": "annual",
     "period_start": "2024-10-01", "value": 110_000_000_000},
    {**QUESTION, "id": "quarter-1", "period_start": "2025-07-01",
     "value": 28_000_000_000},
]


@server.tool()
def financial_statements(ticker: str) -> dict:
    """Return annual and quarterly synthetic replay records for inspection."""
    return {"records": [row for row in RECORDS if row["ticker"] == ticker.upper()]}


@server.tool()
def live_statement(case: str, ticker: str) -> dict:
    """Return the evidence workpaper for an allowlisted statement question and ticker."""
    ticker = ticker.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,15}", ticker):
        raise ValueError("Invalid ticker symbol")
    return fetch(case, ticker)


def review(records, evidence_id):
    evidence = next((r for r in records if r["id"] == evidence_id), None)
    checks = {
        key: ("missing" if evidence is None else
              "pass" if evidence.get(key) == expected else "mismatch")
        for key, expected in QUESTION.items()
    }
    verdict = ("insufficient_evidence" if evidence is None else
               "verified" if all(v == "pass" for v in checks.values())
               else "mismatch")
    return {
        "request": QUESTION, "tool": "financial_statements",
        "arguments": {"ticker": QUESTION["ticker"]}, "candidate_evidence_id": evidence_id,
        "evidence": evidence, "checks": checks, "verdict": verdict,
        "data_mode": "synthetic_replay",
        "scope": "Record and request alignment. No financial or statutory assurance.",
    }


async def run(case, ticker):
    picks = {"annual": "annual-1", "quarter": "quarter-1", "missing": "missing"}
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve()), "serve"])
    name = "live_statement" if case in QUESTIONS else "financial_statements"
    arguments = {"case": case, "ticker": ticker} if case in QUESTIONS else {"ticker": QUESTION["ticker"]}
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            listing = await session.list_tools()
            if name not in {item.name for item in listing.tools}:
                raise RuntimeError("Financial statements tool was not discovered")
            result = await session.call_tool(name, arguments)
            if getattr(result, "is_error", getattr(result, "isError", False)):
                raise RuntimeError("MCP tool call failed")
            payload = (getattr(result, "structured_content", None)
                       or getattr(result, "structuredContent", None)
                       or json.loads(result.content[0].text))
    if case in QUESTIONS:
        return {**payload, "tool": name, "arguments": arguments}
    return review(payload["records"], picks[case])


class Handler(BaseHTTPRequestHandler):
    def respond(self, data, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlsplit(self.path).path == "/":
            self.respond((ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self.respond(b"Not found", "text/plain", 404)

    def do_POST(self):
        url = urlsplit(self.path)
        case = url.path.removeprefix("/review/")
        if url.path != f"/review/{case}" or case not in {"annual", "quarter", "missing", *QUESTIONS}:
            self.respond(b"Unknown scenario", "text/plain", 404)
            return
        ticker = parse_qs(url.query, keep_blank_values=True).get("ticker", ["AAPL"])[0].strip().upper()
        if case in QUESTIONS and not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,15}", ticker):
            self.respond(b'{"error":"Enter a valid Yahoo Finance stock symbol."}', "application/json", 400)
            return
        if not QUERY_SLOTS.acquire(blocking=False):
            self.respond(b'{"error":"The server is busy. Please retry shortly."}', "application/json", 429)
            return
        try:
            result = asyncio.run(asyncio.wait_for(run(case, ticker), timeout=65))
            self.respond(json.dumps(result).encode(), "application/json")
        except Exception:
            self.respond(json.dumps({"error": "The data provider or MCP tool did not complete the query. Please retry."}).encode(), "application/json", 502)
        finally:
            QUERY_SLOTS.release()


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        server.run(transport="stdio")
    else:
        host = os.environ.get("FINANCIAL_MCP_BIND", "127.0.0.1")
        port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8772"))
        ThreadingHTTPServer((host, port), Handler).serve_forever()
