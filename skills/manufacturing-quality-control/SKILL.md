---
name: manufacturing-quality-control
description: >
  Manufacturing quality control procedures — defect code normalization, failure reason
  classification, equipment maintenance log parsing, and test remark standardization.
  Use when the task involves manufacturing data, defect analysis, production quality,
  equipment maintenance records, or industrial failure mode classification.
  Do NOT use for general software bug tracking or IT incident management.
---

# Manufacturing Quality Control

## When to use this skill
- Analyzing manufacturing defect or failure data
- Normalizing non-standard test remarks into standard defect codes
- Parsing equipment maintenance logs for failure patterns
- Mapping free-text quality observations to standardized classification systems
- Tasks involving IPC, ISO, or industry-standard defect taxonomies
- Do NOT use for: software bug tracking, IT helpdesk tickets, general text classification

## Core Concepts

### Defect Code Standardization
Manufacturing test data often contains free-text remarks ("unit failed thermal cycle",
"shorted during HALT") that must be mapped to a standardized codebook. The codebook
typically follows a hierarchical structure:

```
Category (e.g., Electrical) → Subcategory (e.g., Short Circuit) → Code (e.g., EL-SC-001)
```

### Common Defect Categories
1. **Electrical** — short circuits, open circuits, ESD damage, voltage irregularities
2. **Mechanical** — cracks, warping, misalignment, fastener issues
3. **Thermal** — overheating, thermal cycling failure, solder reflow defects
4. **Chemical** — corrosion, contamination, plating defects
5. **Process** — assembly errors, mislabeling, incorrect component placement
6. **Material** — raw material defects, impurity, wrong grade

### Equipment Maintenance Log Structure
Equipment logs typically contain:
- Timestamp and shift ID
- Equipment ID and line number
- Symptom description (free text)
- Action taken
- Parts replaced
- Downtime duration
- Operator notes

## Procedure

### Step 1: Understand the classification system
1. **Read the codebook or taxonomy file** provided in the task inputs.
   Look for files named like `*codebook*`, `*taxonomy*`, `*classification*`, `*failure_codes*`.
2. Identify the hierarchy levels (usually 2-4 levels).
3. Note any special codes: "Other", "Unknown", "N/A".
4. **Success criteria**: You can list all top-level categories and at least 3 subcategories each.

### Step 2: Parse and clean the input data
1. Load the manufacturing data (CSV, Excel, JSON, or database export).
2. Identify the columns containing failure descriptions, test remarks, or maintenance notes.
3. Clean the text:
   - Normalize whitespace and case
   - Expand abbreviations using context (e.g., "HALT" → "Highly Accelerated Life Test")
   - Remove non-informative boilerplate
4. **Do NOT** drop rows with missing remarks — flag them as "Unclassified" instead.
5. **Success criteria**: Every row has a clean text field ready for classification.

### Step 3: Map remarks to standard codes
1. For each remark, find the best-matching codebook entry using:
   - **Keyword matching**: match technical terms first (e.g., "short" → Electrical/Short Circuit)
   - **Pattern matching**: recognize common patterns ("failed during X", "X defect found")
   - **Context clues**: use equipment type, test name, or process step as secondary signals
2. If multiple categories match, use the most specific one (deepest hierarchy level).
3. If no category matches with confidence, classify as `Uncategorized` — do NOT guess.
4. **Negative example**: "Unit stopped working" — do NOT guess "Electrical" just because it's common.
   Instead, look at what test was running and what equipment was involved.
5. **Success criteria**: Each classification can be traced to a specific keyword or pattern match.

### Step 4: Validate and output
1. Verify distribution across categories — a single category capturing >80% of cases is a red flag.
2. Check for common misclassification pairs (e.g., "Thermal" vs "Electrical" for solder-related issues).
3. Output in the format required by the task (JSON, CSV with added columns, etc.).
4. Include confidence level per classification if the task requires it.
5. **Success criteria**: Output format matches task spec exactly.

### Step 5: Equipment maintenance — failure pattern identification
When the task involves equipment maintenance logs:
1. Group failures by equipment ID and failure type.
2. Calculate Mean Time Between Failures (MTBF) = total_operating_hours / number_of_failures.
3. Identify top-N failure modes by frequency and by downtime contribution.
4. Flag repeating failures (same equipment, same symptom within 30 days).
5. **Negative example**: Do NOT calculate MTBF across different equipment models — they have
   different failure characteristics and should be analyzed separately.

## Worked Example

### Input
```
Test remark: "Unit failed thermal cycle test at -40C, solder joint cracked on U12"
```

### Analysis
1. Keywords: "thermal cycle", "solder joint cracked"
2. Primary category: Mechanical (crack) or Thermal (thermal cycle)?
   → "solder joint cracked" is the failure, "thermal cycle" is the test.
   → Primary: Mechanical → Subcategory: Solder Joint Defect
3. Contributing factor: Thermal stress during cycling
4. Code: ME-SJ-003 (Solder joint crack under thermal stress)

### Output
```json
{
  "defect_code": "ME-SJ-003",
  "primary_category": "Mechanical",
  "subcategory": "Solder Joint Defect",
  "confidence": "high",
  "evidence": ["solder joint cracked", "thermal cycle test"]
}
```

## References

For detailed defect taxonomies, consult:
- IPC-9261A: In-Process DPMO and Estimated Yield for Printed Board Assemblies
- ISO 14224: Petroleum and natural gas industries — Collection and exchange of reliability
  and maintenance data for equipment
- The specific codebook file provided in the task inputs (always read it first)
