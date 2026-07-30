---
name: financial-sec-analysis
description: >
  Analyzing SEC 13F filings data (INFOTABLE.tsv, COVERPAGE.tsv). Use when the task
  involves processing quarterly institutional investment holdings, aggregating portfolio
  values by fund/manager, comparing holdings across quarters, identifying stock classes,
  or finding top holders of specific securities by CUSIP.
  Do NOT use for other SEC forms (10-K, 10-Q, 8-K) unless they share the same TSV structure.
---

# SEC 13F Holdings Analysis

This skill covers the SEC's 13F filings — quarterly reports filed by institutional
investment managers with >$100M in assets. The filings use a standardized TSV format.

## Data Format

13F data comes in two TSV files per quarter:
- **COVERPAGE.tsv**: metadata — `ACCESSION_NUMBER`, `FILINGMANAGER_NAME`, `REPORTTYPE`, `QUARTER`
- **INFOTABLE.tsv**: holdings — `ACCESSION_NUMBER`, `NAMEOFISSUER`, `TITLEOFCLASS`, `CUSIP`, `VALUE` (in $1000s), `SHARES`, `PUT/CALL`

Key fact: `VALUE` is in **thousands of dollars** ($1000s). A VALUE of 5000 = $5,000,000.

## Procedure

### Step 1: Load the data
```python
import pandas as pd
import json

# Load cover pages (fund metadata) and info tables (holdings)
info = pd.read_csv("INFOTABLE.tsv", sep="\t")
cover = pd.read_csv("COVERPAGE.tsv", sep="\t")
```

If multiple quarters are provided, load each separately with quarter labels.
Use `sep="\t"` — these are tab-separated, even though the extension is `.tsv`.

**Success criteria**: `info.shape[0]` > 0 and `cover.shape[0]` > 0.

### Step 2: Find a specific fund's filing
Use `FILINGMANAGER_NAME` (case-insensitive match):
```python
fund_name = "renaissance technologies llc"
fund_accession = cover[cover["FILINGMANAGER_NAME"].str.lower() == fund_name].iloc[0]["ACCESSION_NUMBER"]
fund_holdings = info[info["ACCESSION_NUMBER"] == fund_accession]
```

**Do NOT** use exact substring matching without `.str.lower()` — fund names have inconsistent casing.

### Step 3: Aggregate by portfolio

**Total portfolio value** (sum of all holdings for a fund):
```python
total_value = float(fund_holdings["VALUE"].astype(float).sum())
```

**Count holdings by stock class** (filtering common stock):
```python
stock_keywords = [
    "com", "common stock", "cl a", "com new", "class a", "stock", "common",
    "com cl a", "com shs", "sponsored adr", "adr", "equity", "cmn", "cl b",
    "ord shs", "cl a com", "class a com", "cap stk cl a", "comm stk",
    "cl b new", "cap stk cl c", "cl a new", "foreign stock", "shs cl a"
]
is_stock = fund_holdings["TITLEOFCLASS"].str.lower().isin(stock_keywords)
stock_count = int(is_stock.sum())
```

### Step 4: Compare holdings across quarters
When comparing Q2→Q3 for a fund:
```python
# Get holdings per quarter by CUSIP (join on security identifier)
q2_holdings = q2_info[q2_info["ACCESSION_NUMBER"] == q2_accession].groupby("CUSIP").agg({
    "NAMEOFISSUER": "first", "TITLEOFCLASS": "first", "VALUE": "sum"
})
q3_holdings = q3_info[q3_info["ACCESSION_NUMBER"] == q3_accession].groupby("CUSIP").agg({
    "NAMEOFISSUER": "first", "TITLEOFCLASS": "first", "VALUE": "sum"
})

# Merge
merged = pd.merge(q3_holdings, q2_holdings, how="outer",
                  suffixes=("", "_base"), on="CUSIP")
merged["VALUE"] = merged["VALUE"].fillna(0)
merged["VALUE_base"] = merged["VALUE_base"].fillna(0)
merged["ABS_CHANGE"] = merged["VALUE"] - merged["VALUE_base"]

# Top 5 largest increases
top_buys = merged[merged["ABS_CHANGE"] > 0].nlargest(5, "ABS_CHANGE")
top_cusips = top_buys.index.tolist()
```

### Step 5: Find top holders of a specific security
Given a CUSIP (e.g., "69608A108" for Palantir):
```python
cusip_holdings = info[info["CUSIP"] == target_cusip]
# Aggregate by fund
fund_totals = cusip_holdings.groupby("ACCESSION_NUMBER").agg({"VALUE": "sum"})

# Get fund names
top_funds = []
for acc_num, row in fund_totals.nlargest(3, "VALUE").iterrows():
    manager = cover[cover["ACCESSION_NUMBER"] == acc_num].iloc[0]["FILINGMANAGER_NAME"]
    top_funds.append(manager)
```

## Negative Examples

- **Do NOT** treat VALUE as raw dollars — it's in $1000s. If the task asks for dollar amounts, multiply by 1000.
- **Do NOT** use `.merge()` without `how="outer"` when comparing quarters — new/closed positions must be captured.
- **Do NOT** forget `fillna(0)` on VALUE columns after outer join — NaN means zero position, not zero value.
- **Do NOT** filter by stock class before summing total portfolio value — the `VALUE` column already represents fair market value of all securities.

## Worked Example

Task: "What was Renaissance Technologies' total 13F portfolio value in Q3 2025?"

```python
q3_cover = pd.read_csv("/root/2025-q3/COVERPAGE.tsv", sep="\t")
q3_info = pd.read_csv("/root/2025-q3/INFOTABLE.tsv", sep="\t")
renaissance = q3_cover[q3_cover["FILINGMANAGER_NAME"].str.lower() == "renaissance technologies llc"].iloc[0]
renaissance_holdings = q3_info[q3_info["ACCESSION_NUMBER"] == renaissance["ACCESSION_NUMBER"]]
total = float(renaissance_holdings["VALUE"].astype(float).sum())
# total is in $1000s — multiply for actual dollars
print(f"${total * 1000:,.0f}")
```
