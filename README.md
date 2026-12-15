# Financial MCP Review

A local browser workbench for calling financial tools over MCP and inspecting the evidence behind an answer.

## Run locally

Use Python 3.13.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8772. To use another local port, run `python app.py 8774`.

## Live AAPL statements

Choose a predefined question and run the review. The browser calls the local application, which discovers and invokes a read-only MCP tool over stdio. The tool queries Yahoo Finance through yfinance. The downloadable JSON workpaper includes the provider table, field, reporting period, currency, retrieval time and check results. This version uses predefined questions and does not ask an LLM to interpret prompts.

| Scenario | What the checker does |
| --- | --- |
| Latest quarter | Reads quarterly operating revenue and net income from the same period. |
| Latest annual period | Reads net income from the annual income statement. |
| Latest quarterly cash flow | Reads operating cash flow from the quarterly cash flow statement. |
| Latest quarterly total revenue | Looks for the provider's exact Total Revenue field. It does not substitute Operating Revenue. |
| Historical as-of date | Returns insufficient evidence because the adapter cannot verify filing availability on that past date. |

During a browser run, the annual and quarterly income statements shared the same period-end date, despite representing different reporting periods. The quarterly snapshot exposed Operating Revenue but did not expose Total Revenue. Provider schemas and data can change. Verification in this app means that the selected provider record aligns with the request; it is not independent verification against the original filing.

The live mode needs network access and no API key. The repository does not ship raw Yahoo Finance snapshots. See the [yfinance project notes](https://github.com/ranaroussi/yfinance) for data-use context.

## Synthetic replay

The three replay scenarios use synthetic values. Select annual evidence to see a period mismatch, quarterly evidence to see a pass, or missing evidence to see an insufficient-evidence verdict. These scenarios illustrate record alignment and do not evaluate an LLM's evidence selection.
