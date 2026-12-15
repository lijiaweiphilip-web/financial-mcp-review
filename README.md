# Financial MCP Review

A small browser workbench for reviewing whether an MCP tool result actually supports a financial claim.

The built-in AAPL scenario uses **synthetic values**, inspired by an annual-versus-quarterly mix-up. The app discovers and calls a local read-only MCP tool over stdio, checks the chosen evidence against the request, and exports a JSON workpaper. The three examples show mismatched, matching, and missing evidence. The checks cover this request and are not audit opinions.

## Run locally

Python 3.13 was used for development.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8772 and select **Run review**. The server binds to loopback. The replay needs no API key and makes no market-data requests.

## What to try

1. Select the annual record. The reporting-period check should flag it even though the end date matches.
2. Select the quarterly record. Check that it passes and download its workpaper.
3. Select the missing record. Check that no value is presented as verified.

The current prototype uses one ticker, one metric, and three curated scenarios. It checks explicit evidence against a fixed request. It does not evaluate a model's ability to choose the evidence.
