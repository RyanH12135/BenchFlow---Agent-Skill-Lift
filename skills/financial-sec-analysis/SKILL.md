---
name: financial-sec-analysis
description: >
  Financial analysis procedures for SEC filings, financial statement analysis,
  regulatory reporting standards (GAAP/IFRS), and EDGAR database workflows.
  Use when the task involves SEC filings (10-K, 10-Q, 8-K), financial ratio
  calculation, XBRL data extraction, balance sheet / income statement / cash flow
  analysis, or regulatory financial data processing.
  Do NOT use for personal finance, cryptocurrency analysis, or non-US regulatory filings
  (e.g., ESMA, FCA) unless the task explicitly bridges standards.
---

# Financial SEC Analysis

## When to use this skill
- Processing or analyzing SEC filings (10-K, 10-Q, 8-K, S-1, etc.)
- Calculating financial ratios from company financial statements
- Extracting structured data from XBRL-tagged filings
- Building financial models from reported data
- Tasks involving US public company financial data from EDGAR
- Do NOT use for: cryptocurrency analysis, personal finance, non-SEC regulatory filings
  unless the task explicitly asks to bridge reporting standards

## Core Concepts

### SEC Filing Types

| Form | Content | Frequency |
|------|---------|-----------|
| 10-K | Annual report — full financials, MD&A, risk factors, audited | Annual |
| 10-Q | Quarterly report — condensed financials, updated MD&A | Quarterly |
| 8-K | Current report — material events (acquisitions, bankruptcies, etc.) | As needed |
| S-1 | IPO registration statement | One-time |
| DEF 14A | Proxy statement — executive compensation, shareholder votes | Annual |

### Financial Statement Structure

Every 10-K/10-Q contains three core statements:

1. **Balance Sheet** (Statement of Financial Position)
   - Assets = Liabilities + Shareholders' Equity
   - Current vs. Non-current classification

2. **Income Statement** (Statement of Operations)
   - Revenue → Gross Profit → Operating Income → Net Income
   - EPS = Net Income / Weighted Average Shares Outstanding

3. **Cash Flow Statement**
   - Operating, Investing, and Financing activities
   - Reconciles net income to actual cash movement

### Key Financial Ratios

| Category | Ratio | Formula |
|----------|-------|---------|
| Profitability | Gross Margin | (Revenue - COGS) / Revenue |
| Profitability | Net Margin | Net Income / Revenue |
| Profitability | ROE | Net Income / Shareholders' Equity |
| Profitability | ROA | Net Income / Total Assets |
| Liquidity | Current Ratio | Current Assets / Current Liabilities |
| Liquidity | Quick Ratio | (Current Assets - Inventory) / Current Liabilities |
| Leverage | Debt-to-Equity | Total Liabilities / Shareholders' Equity |
| Valuation | P/E Ratio | Stock Price / Earnings Per Share |
| Efficiency | Asset Turnover | Revenue / Total Assets |

## Procedure

### Step 1: Locate the relevant filing
1. If the task provides filing data directly (JSON, CSV, XBRL), load it first.
2. If you need to fetch from EDGAR:
   - Use the SEC EDGAR full-text search or CIK lookup
   - CIK (Central Index Key) is a 10-digit identifier for each filer
   - Filing URLs follow: `https://www.sec.gov/Archives/edgar/data/{CIK}/{accession-number}/`
3. **Success criteria**: You have the correct filing type and fiscal period confirmed.

### Step 2: Parse financial statements
1. **XBRL format**: Use an XBRL parser. Key elements are tagged with US-GAAP taxonomy concepts:
   - `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax`
   - `us-gaap:NetIncomeLoss`
   - `us-gaap:AssetsCurrent`
   - `us-gaap:LiabilitiesCurrent`
2. **HTML/Text format**: Look for standardized section headers. 10-K items follow a fixed order:
   - Item 1: Business → Item 7: MD&A → Item 8: Financial Statements → Item 15: Exhibits
3. **Negative example**: Do NOT confuse "Revenue" with "Net Revenue" or "Gross Revenue"
   — the differences matter and using the wrong one produces incorrect ratios.
4. **Success criteria**: You can extract at minimum: total revenue, net income, total assets,
   total liabilities, and operating cash flow for at least one fiscal period.

### Step 3: Calculate financial metrics
1. Always calculate from the **reported** (as-stated) figures, not adjusted/pro-forma.
2. Use the correct period: trailing twelve months (TTM) for valuation ratios,
   fiscal year for annual comparisons.
3. Round to 2 decimal places for ratios, whole numbers (with commas) for dollar amounts.
4. **Negative example**: ROE calculated with average equity vs. period-end equity can differ
   by 2-5pp. Check which method the task requires.
5. **Success criteria**: Each ratio can be traced back to specific line items in the source filing.

### Step 4: Validate outputs
1. Sanity check: profit margins should typically be in 0-50% range for non-financial companies.
   Values outside [-100%, 200%] are almost certainly errors.
2. Check for sign errors: revenue and assets should be positive; net income can be negative.
3. Cross-verify: if ROE > 100%, check if equity is unusually small (possible data error).
4. **Success criteria**: All computed ratios pass sanity checks.

### Step 5: Format output per task spec
Financial tasks typically require specific output formats:
- Dollar amounts: use the same unit as the source (millions, thousands, or raw)
- Dates: use the format specified in the task, default to YYYY-MM-DD
- JSON output: nest by fiscal period, then by statement type
- CSV output: one row per company-period, columns for each metric

## Worked Example

### Input
Task: "Calculate the current ratio and debt-to-equity ratio for Apple Inc.'s latest 10-K"

### Analysis
1. Locate Apple's CIK: 0000320193
2. Fetch latest 10-K → extract from the balance sheet (in millions):
   - Current Assets: $143,566
   - Current Liabilities: $145,308
   - Total Liabilities: $302,083
   - Shareholders' Equity: $62,146
3. Current Ratio = 143,566 / 145,308 = 0.988
4. Debt-to-Equity = 302,083 / 62,146 = 4.86
5. Sanity check: Current ratio < 1 is unusual → flag but don't alter (it's the real data)

### Output
```json
{
  "company": "Apple Inc.",
  "fiscal_year": 2024,
  "current_ratio": 0.99,
  "debt_to_equity": 4.86,
  "source": "10-K, Item 8, Consolidated Balance Sheets"
}
```

## References

- SEC EDGAR: https://www.sec.gov/edgar
- US GAAP Taxonomy: https://fasb.org/xbrl
- For detailed ratio definitions, see the specific task instructions — different
  tasks may define ratios with slight variations (e.g., including/excluding leases from debt)
