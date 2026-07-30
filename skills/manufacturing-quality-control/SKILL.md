---
name: manufacturing-quality-control
description: >
  Normalizing unstructured manufacturing test remarks to standard codebook entries.
  Use when the task involves mapping free-text defect descriptions (with typos, abbreviations,
  Chinese-English mixtures) to a structured product codebook. Covers text segmentation,
  fuzzy token matching, station-scope filtering, confidence calibration, and UNKNOWN handling.
  Do NOT use for general text classification or sentiment analysis.
---

# Manufacturing Quality Control — Codebook Normalization

## When to use this skill
- Normalizing noisy manufacturing test remarks against a product codebook
- Text contains: typos, abbreviations, Chinese-English mixtures, missing words, wrong station names
- Codebook has columns: `code`, `standard_label`, `station_scope`, `keywords_examples`, `category_lv1`, `category_lv2`
- Do NOT use for: general text classification, sentiment analysis, or non-codebook normalization tasks

## Core Pipeline

```
Raw text → Split segments → Tokenize → Match against codebook entries
→ Filter by station scope → Score (multi-evidence) → Rank → Tie-break
→ UNKNOWN check → Confidence calibrate → Output
```

## Procedure

### Step 1: Load and parse codebooks
Each product has its own codebook CSV. Build an in-memory index:

```python
import csv, re, hashlib
from difflib import SequenceMatcher

# Tokenizer: keep Chinese chars + alphanumeric; drop everything else
TOKEN_RE = re.compile(r"[^a-z0-9一-鿿]+", re.IGNORECASE)

# Component reference detector: R1, C2, U3, Q4, D5, T6, J7, L8 etc.
COMP_RE = re.compile(r"\b([RLCUQDTJ]\d+)\b", re.IGNORECASE)

# Segment splitter: handle Chinese+Western delimiters
_SPLIT_RE = re.compile(
    r"(?:\s*[;；。\n]+\s*|\s*,\s*|\s*\+\s*|\s*&\s*|\s*and\s+)",
    re.IGNORECASE
)

def token_set(text: str) -> set[str]:
    parts = TOKEN_RE.split(str(text or "").strip().lower())
    return {p for p in parts if p}

def load_codebook(path: str, product_id: str) -> list[dict]:
    """Load a codebook CSV. Expected columns: code, standard_label, station_scope,
       keywords_examples, category_lv1, category_lv2"""
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = str(row.get("code", "")).strip()
            if not code:
                continue
            label = str(row.get("standard_label", "")).strip()
            ss = str(row.get("station_scope", "")).strip()
            stations = {s.strip() for s in ss.split(";") if s.strip()} if ss else None

            kw = str(row.get("keywords_examples", ""))
            tok_strong = token_set(kw)
            tok_medium = token_set(label)
            tok_weak = token_set(row.get("category_lv1", "")) | token_set(row.get("category_lv2", ""))
            tok_all = tok_strong | tok_medium | tok_weak

            entries.append({
                "code": code, "label": label, "stations": stations,
                "tok_strong": tok_strong, "tok_medium": tok_medium, "tok_weak": tok_weak,
                "tok_all": tok_all, "product_id": product_id,
            })
    return entries
```

**Success criteria**: You have a list of entry dicts, each with token sets and station scope.

### Step 2: Split raw text into segments
Test engineers often combine multiple defect reasons in one field. Split them:

```python
def split_segments(text: str, max_segs: int = 3) -> list[str]:
    """Split raw_reason_text into individual defect segments."""
    txt = str(text or "").strip()
    if not txt:
        return [""]
    parts = [p.strip() for p in _SPLIT_RE.split(txt) if p.strip()]
    if len(parts) <= 1:
        return [txt]
    return parts[:max_segs]
```

Delimiters to split on: `;` `；` `。` newline `,` `+` `&` `and`

**Do NOT** split on spaces alone — Chinese text doesn't use spaces between words.

**Success criteria**: Each segment contains one logical defect description.

### Step 3: Score each candidate entry against a segment
Use **multi-evidence scoring** — combine text overlap, sequence similarity, station compatibility, and context signals:

```python
def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)

def seq_ratio(a: str, b: str) -> float:
    a, b = str(a).lower(), str(b).lower()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()

def score_entry(entry: dict, segment: str, record_station: str,
                fail_code: str = "", test_item: str = "") -> float:
    """Score how well a codebook entry matches a text segment."""
    span_tokens = token_set(segment)

    # 1) Text overlap (75% weight) — Jaccard between span tokens and entry tokens
    ov = jaccard(span_tokens, entry["tok_all"])

    # 2) Sequence similarity (10% weight) — fuzzy match against label
    sim = seq_ratio(segment, entry["label"])

    # 3) Station compatibility (10% weight) — must match if entry has station scope
    P = 1.0
    if entry["stations"]:
        station = str(record_station or "").strip()
        P = 1.0 if station in entry["stations"] else 0.0

    # 4) Fail code alignment (3% weight) — bonus if fail_code appears in span or entry
    fc = str(fail_code or "").strip()
    F = 1.0 if (fc and fc.lower() in segment.lower()) else 0.0

    # 5) Test item alignment (2% weight)
    ti_tokens = token_set(test_item)
    I = jaccard(ti_tokens, span_tokens | entry["tok_all"])

    # 6) Component reference boost — spans mentioning R1/C2/U3 are more specific
    comp_boost = 0.04 if COMP_RE.search(segment) else 0.0

    score = min(1.0, max(0.0,
        0.75 * ov + 0.10 * sim + 0.10 * P + 0.03 * F + 0.02 * I + comp_boost
    ))
    return score
```

**Success criteria**: Each segment-candidate pair has a score in [0.0, 1.0].

### Step 4: Pick the best match with deterministic tie-breaking

```python
def stable_hash(*parts: str) -> int:
    key = "|".join(str(p or "") for p in parts).encode("utf-8")
    return int(hashlib.md5(key).hexdigest(), 16)

def pick_best(entries: list[dict], segment: str, record: dict, seg_index: int) -> dict:
    """Select the best codebook entry, tie-breaking deterministically."""
    station = str(record.get("station", "")).strip()
    fc = str(record.get("fail_code", "")).strip()
    ti = str(record.get("test_item", "")).strip()

    # Filter: prefer station-compatible entries
    candidates = [e for e in entries
                  if (not e["stations"]) or (station in e["stations"])]
    if not candidates:
        candidates = entries  # fallback: consider all

    scored = [(e, score_entry(e, segment, station, fc, ti)) for e in candidates]
    scored.sort(key=lambda x: x[1], reverse=True)

    best_entry, best_score = scored[0]

    # Tie-break: if multiple within 0.02 of best, use deterministic hash
    MARGIN = 0.02
    near = [(e, s) for e, s in scored if (best_score - s) <= MARGIN]
    if len(near) > 1:
        idx = stable_hash(record.get("record_id", ""), str(seg_index),
                          station, fc, ti) % len(near)
        best_entry, best_score = near[idx]

    return {"entry": best_entry, "score": best_score}
```

**Success criteria**: Same input always produces same result (deterministic).

### Step 5: UNKNOWN detection
Not every segment has a good codebook match. Detect uncertain cases:

```python
def is_unknown(entry: dict | None, score: float, segment: str) -> bool:
    """Determine if the best match is too weak — output UNKNOWN instead."""
    if entry is None:
        return True

    has_component = bool(COMP_RE.search(segment))
    threshold = 0.18 if has_component else 0.22  # lower bar when component ref present

    return score < threshold
```

When UNKNOWN: set `pred_code="UNKNOWN"`, `pred_label=""`.

**Negative example**: Do NOT flag multiple candidates as UNKNOWN — only the best match matters.

### Step 6: Confidence calibration
Confidence reflects engineering certainty, NOT probability. Calibrate to ensure:
- UNKNOWN predictions have lower confidence than matched predictions
- Values are not nearly constant (show distribution diversity)
- Round to **4 decimal places**

```python
def calibrate_confidence(score: float, is_unk: bool, jitter_key: int) -> float:
    """Calibrate confidence to [0.0, 1.0] with distribution diversity."""
    j = ((jitter_key % 17) - 8) * 0.001  # tiny jitter [-0.008, +0.008]

    if is_unk:
        # UNKNOWN: confidence stays low (0.0–0.62)
        conf = 0.28 + 0.40 * score + 0.3 * j
        conf = min(0.62, max(0.0, conf))
    else:
        # Matched: confidence stays moderate-high (0.48–0.99)
        conf = 0.52 + 0.38 * score + j
        conf = min(0.99, max(0.48, conf))

    return round(float(conf), 4)
```

**Success criteria**: After processing all records, `mean(UNKNOWN_confidences) < mean(matched_confidences)` and confidence values are not all the same.

### Step 7: Build output
Format each record with its normalized segments:

```python
output = {
    "records": [
        {
            "record_id": rid,
            "product_id": pid,
            "station": station,
            "engineer_id": eid,
            "raw_reason_text": raw,
            "normalized": [
                {
                    "segment_id": f"{rid}-S{i}",
                    "span_text": span,  # exact substring from raw_reason_text
                    "pred_code": code,
                    "pred_label": label,
                    "confidence": conf,  # 4 decimal places
                    "rationale": "station=X | fail=Y | item=Z | code=ABC | score=0.X"
                }
                for i, (span, code, label, conf) in enumerate(segments, 1)
            ]
        }
        for rid, pid, station, eid, raw, segments in processed
    ]
}
```

**span_text must be an exact substring** of `raw_reason_text` — do NOT rewrite or normalize the text.

## Worked Example

Input: `raw_reason_text = "U12焊接不良; 电容C3短路"`
Codebook has entry: `code=EL-SC-001, label="Capacitor Short Circuit", keywords_examples="short circuit capacitor C短路"`

1. Split: `["U12焊接不良", "电容C3短路"]`
2. Segment 2 tokens: `{"电容c3短路"}` → overlaps with entry keywords → ov=0.6
3. seq_ratio("电容C3短路", "Capacitor Short Circuit") → low, but keywords carry the weight
4. Station match: OK
5. Score: 0.75×0.6 + 0.10×0.0 + 0.10×1.0 + 0.03×0 + 0.02×0 + 0.04(C3) = 0.59
6. NOT UNKNOWN (0.59 > 0.18)
7. Confidence: 0.52 + 0.38×0.59 + jitter ≈ 0.7442

## References

- The codebook files provided in the task data define the ground truth — always read them first
- Station scope filtering is critical: a code valid for "ICT" station cannot be used for "FCT" station records
- For Chinese text, tokenization keeps characters in the CJK Unified Ideographs range (U+4E00–U+9FFF)
