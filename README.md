# Financial MCP Review

**Query company financial statements through MCP and inspect the evidence behind each result.**

## Live demo

**[Open the public stock query app](https://financial-mcp-review.onrender.com/)**

1. Pick a live example or enter your own Yahoo Finance ticker and financial question.
2. Click **Run review** to see the figures, reporting periods, currencies, and issuer links where available.
3. Open **Review checks** to inspect the verdict, or download the JSON workpaper for the tool arguments and evidence.

Prefilled examples: [Apple (AAPL)](https://financial-mcp-review.onrender.com/?case=live-quarter&ticker=AAPL) · [SAP (SAP.DE)](https://financial-mcp-review.onrender.com/?case=live-quarter&ticker=SAP.DE) · [Toyota (7203.T)](https://financial-mcp-review.onrender.com/?case=live-quarter&ticker=7203.T). Copy the address after a query to share its inputs.

The public demo requires no account. The first visit may take longer if the Render service has been idle.

## Run in GitHub Codespaces

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/lijiaweiphilip-web/financial-mcp-review?quickstart=1)

1. Click **Open in GitHub Codespaces** and create a codespace. GitHub sign-in and available Codespaces quota are required.
2. Wait for setup to finish. Codespaces starts the app automatically on port **8772**. If the app tab does not open, use **Ports → Financial MCP Review → Open in Browser**.
3. Enter a Yahoo Finance ticker (for example, **AAPL**, **MSFT**, **SAP.DE**, or **7203.T**), choose a question, then click **Run review**. Click **Download workpaper** to save the evidence and checks as JSON.

The app runs inside your codespace. Each live query calls a read-only MCP tool over stdio and fetches financial data for that ticker from Yahoo Finance through yfinance. No financial data API key is needed.

| Try this | What you can check |
| --- | --- |
| Latest quarterly versus annual net income | The same period-end date may refer to different reporting periods. |
| Quarterly profitability | Gross profit, operating income and diluted earnings per share. |
| Quarterly or annual balance sheet | Assets, liabilities and stockholders’ equity. |
| Annual cash flow and results | Operating cash flow, capital expenditure and free cash flow, or revenue and income. |
| Quarterly operating cash flow | The source table, exact provider field, period and units. |
| Latest quarterly total revenue | The app reports a missing field when the exact provider field is absent. |
| Revenue as of a past date | The app reports insufficient evidence when a current snapshot cannot establish filing availability on that date. |
| Synthetic annual, quarterly or missing evidence | Reproduce a mismatch, a pass and an insufficient-evidence result without market data. |

## Run locally

Use Python 3.13.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:8772](http://127.0.0.1:8772). The app binds to loopback. To use another port, run `python app.py 8774`.

## How it works

**Browser → local web app → MCP client → Python MCP server → yfinance**

Records include the provider table and field, reporting period, reporting currency, value, and retrieval time. Tickers and statement coverage depend on the provider. When Yahoo Finance omits reporting currency, selected matching records can use issuer disclosures. The workpaper retains both dates when the issuer fiscal date differs from the provider label. Toyota’s disclosure corroborates the values at its displayed precision. Other missing fields or currencies are shown as insufficient evidence. The replay values are synthetic. Live results are provider snapshots, and the checks cover request-to-record alignment without independently verifying company disclosures. The interface uses a small set of predefined questions. No Yahoo Finance snapshots are distributed in this repository. See the [yfinance data-use notes](https://github.com/ranaroussi/yfinance).
