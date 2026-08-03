---
name: financial-sec-analysis
description: >
  SEC 13F filings analysis toolkit. Use when the task involves analyzing quarterly
  institutional investment holdings (13F), computing portfolio AUM, tracking holdings
  changes between quarters, finding top holders of specific securities by CUSIP, or
  fuzzy-searching fund/stock metadata. Provides executable Python scripts for 13F data.
  Do NOT use for 10-K/10-Q annual report analysis or non-SEC regulatory filings.
---

# SEC 13F Holdings Analysis

Provides Python scripts for analyzing SEC 13F quarterly filings data.

## Scripts

All scripts accept `--help` for full usage. Run from the task workspace directory
where the TSV files are located.

### `one_fund_analysis.py` — Fund portfolio summary

Analyze a single fund's holdings in one quarter:
```bash
python3 scripts/one_fund_analysis.py \
    --quarter <quarter-dir> \
    --accession_number <ACCESSION_NUMBER>
```
Outputs: total holdings count, AUM (in $1000s), stock holdings count, and more.

Compare holdings between two quarters:
```bash
python3 scripts/one_fund_analysis.py \
    --quarter <quarter-dir> \
    --accession_number <ACCESSION_NUMBER> \
    --baseline_quarter <prev-quarter-dir> \
    --baseline_accession_number <PREV_ACCESSION_NUMBER>
```
Outputs: newly purchased stocks (ranked by notional value), sold stocks, position changes.

### `holding_analysis.py` — Top holders of a security

Find which funds hold a specific stock:
```bash
python3 scripts/holding_analysis.py \
    --cusip <CUSIP> \
    --quarter <quarter-dir> \
    --topk <N>
```
Outputs: top N funds holding the CUSIP, ranked by notional value.

### `search_fund.py` — Fuzzy fund name search

Find a fund's ACCESSION_NUMBER when you have an approximate name:
```bash
python3 scripts/search_fund.py \
    --keywords "<partial fund name>" \
    --quarter <quarter-dir> \
    --topk 10
```
Outputs: ranked list of matching funds with ACCESSION_NUMBER, name, and address.

### `search_stock_cusip.py` — Fuzzy CUSIP/stock search

Find a security's CUSIP by name:
```bash
python3 scripts/search_stock_cusip.py \
    --keywords "<partial stock name>" \
    --quarter <quarter-dir> \
    --topk 10
```

## Procedure

### Step 1: Unzip the data
13F data is typically provided as zip files:
```bash
unzip -o "13f-<quarter>.zip" -d "<quarter-dir>/"
```
This extracts COVERPAGE.tsv and INFOTABLE.tsv.

### Step 2: Identify the target fund
Use `search_fund.py` to find the ACCESSION_NUMBER for the fund you need.

### Step 3: Run the analysis
Use `one_fund_analysis.py` for portfolio summaries, `holding_analysis.py` for CUSIP lookups.

### Step 4: Extract answers
The scripts print results to stdout. Parse the required answers from the output.

## Key Data Facts

- `VALUE` column is in **thousands of dollars** ($1000s)
- Quarter directories contain COVERPAGE.tsv (fund metadata) and INFOTABLE.tsv (holdings)
- `ACCESSION_NUMBER` uniquely identifies a fund's filing in a quarter
- Fund names in FILINGMANAGER_NAME may have inconsistent casing — always use fuzzy search

## Negative Examples

- Do NOT try to parse TSV files manually — use the provided scripts
- Do NOT treat VALUE as raw dollars without multiplying by 1000
- Do NOT use exact string matching for fund names — use search_fund.py
