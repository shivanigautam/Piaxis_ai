# PiAxis Context Matching Tool

A small Python/FastAPI API that matches building element junction context to
suggested construction details from an in-memory library.

Built as part of the PiAxis AI product assessment (March 2026).

---

## What It Does

Given a building element context:

```json
{
  "host_element": "External Wall",
  "adjacent_element": "Slab",
  "exposure": "External"
}
```

It returns the best-matching construction detail with a confidence score:

```json
{
  "suggested_detail": "External Wall-Slab Junction Waterproofing",
  "confidence": 1.0,
  "reason": "Exact match on host, adjacent, and exposure",
  "detail_id": "D001",
  "notes": "Includes membrane layer and drainage channel at base."
}
```

---

## Setup & Run

### Step 1 — Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/piaxis-context-matcher.git
cd piaxis-context-matcher
```

### Step 2 — Create virtual environment (recommended)

```bash
python -m venv .venv
```

Activate it:

- **Windows:**
```bash
.venv\Scripts\activate
```

- **Mac/Linux:**
```bash
source .venv/bin/activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Run the server

```bash
python -m uvicorn main:app --reload
```

Server runs at: `http://127.0.0.1:8000`

---

## Test the API

### Option 1 — Interactive docs (easiest)

Open browser and go to:
```
http://127.0.0.1:8000/docs
```

Click **POST /match** → **Try it out** → paste your JSON → **Execute**

### Option 2 — curl

```bash
curl -X POST http://127.0.0.1:8000/match \
  -H "Content-Type: application/json" \
  -d '{"host_element": "External Wall", "adjacent_element": "Slab", "exposure": "External"}'
```

### Option 3 — Run unit tests

```bash
pytest test_main.py -v
```

Expected output:
```
test_main.py::test_exact_match_scores_1 PASSED
test_main.py::test_two_axis_match_scores_0_7 PASSED
test_main.py::test_case_insensitive_match PASSED
... (14 tests total, all PASSED)
```

---

## Available Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/match` | POST | Match context to best detail |
| `/library` | GET | View all 5 sample details |
| `/health` | GET | Health check |

---

## How Confidence Scoring Works

Each query has 3 axes. Each axis is scored independently:

| Axis | Weight | Reason |
|---|---|---|
| `host_element` | 0.35 | Defines the primary structural element |
| `adjacent_element` | 0.35 | Defines the junction condition |
| `exposure` | 0.30 | Drives waterproofing/thermal requirement |

**Examples:**

| Match type | Score | Reason shown |
|---|---|---|
| All 3 axes match | 1.0 | "Exact match on host, adjacent, and exposure" |
| 2 axes match | 0.70 | "Matched on X, Y; 'Z' did not match — verify before use" |
| 1 axis matches | 0.30 | "Matched on X; 'Y and Z' did not match — verify before use" |
| No match | 0.0 | "No axes matched; manual selection required" |

---

## Assumptions Made

1. **Exact matching (normalised)** — case-insensitive and whitespace-safe.
   No fuzzy text matching. Intentional: fuzzy matching without a real training
   corpus risks surfacing confidently wrong details.

2. **Confidence is computed, not hardcoded** — each axis contributes its weight.
   Score is auditable: 0.70 means 2/3 axes matched.

3. **Partial matches are always surfaced** — returning nothing is worse than
   returning something with a clear warning. The `reason` field explains exactly
   what matched and what didn't.

4. **Exposure tie-breaks slightly** — weighted 0.30 vs 0.35 because the exposure
   condition (External vs Internal) drives the waterproofing requirement, which
   is the most consequential error in this domain.

5. **In-memory library, 5 entries** — as required. No database, no external services.

---

## What I Would Improve With More Time

| Area | Improvement |
|---|---|
| Matching | Replace exact match with embedding similarity so "Outer Wall" matches "External Wall" |
| Library | Load from YAML/JSON so details can be updated without code changes |
| Confidence calibration | Validate scores against real architect feedback; adjust weights empirically |
| Multiple results | Return top-N matches so the user can choose, not just the single best |
| Input validation | Reject unrecognised element types against a controlled vocabulary |
| Auth | Add API key middleware before any real deployment |
| Revit integration | Expose as a Revit plugin endpoint so the context is auto-populated from the active model |

---

## Project Structure

```
piaxis-context-matcher/
    main.py            # FastAPI application + matching logic
    test_main.py       # 14 unit tests (pytest)
    requirements.txt   # All dependencies with pinned versions
    README.md          # This file
```

---

## Author

Product Assessment Submission — PiAxis AI, March 2026
