"""
PiAxis Context Matching Tool
------------------------------
Matches building element junction context (host + adjacent + exposure)
to the best-fit construction detail from an in-memory library.

Design decisions:
- Confidence is COMPUTED, not hardcoded: each matching axis contributes
  independently. This makes scoring auditable and honest.
- Partial matches are surfaced rather than returning nothing — a detail
  that matches 2 of 3 axes is still useful; the reason field explains
  exactly what matched and what didn't.
- Exposure carries a slight tie-breaker weight because getting the
  waterproofing/thermal requirement wrong is the costliest error.
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

app = FastAPI(
    title="PiAxis Context Matching API",
    description="Matches building element context to suggested construction details.",
    version="0.1.0"
)

# ---------------------------------------------------------------------------
# In-memory detail library (5 sample details)
# ---------------------------------------------------------------------------
DETAIL_LIBRARY = [
    {
        "id": "D001",
        "name": "External Wall-Slab Junction Waterproofing",
        "host_element": "External Wall",
        "adjacent_element": "Slab",
        "exposure": "External",
        "notes": "Includes membrane layer and drainage channel at base.",
    },
    {
        "id": "D002",
        "name": "Internal Wall-Slab Junction",
        "host_element": "Internal Wall",
        "adjacent_element": "Slab",
        "exposure": "Internal",
        "notes": "Standard RC connection; no waterproofing required.",
    },
    {
        "id": "D003",
        "name": "Roof Parapet-Slab Flashing Detail",
        "host_element": "Parapet Wall",
        "adjacent_element": "Slab",
        "exposure": "External",
        "notes": "Coping stone with lead flashing; handles thermal movement.",
    },
    {
        "id": "D004",
        "name": "External Wall-Beam Connection",
        "host_element": "External Wall",
        "adjacent_element": "Beam",
        "exposure": "External",
        "notes": "Structural tie with cavity closer; thermal bridge mitigation.",
    },
    {
        "id": "D005",
        "name": "Internal Floor-Column Base",
        "host_element": "Column",
        "adjacent_element": "Slab",
        "exposure": "Internal",
        "notes": "Isolated footing detail; suitable for ground-floor RC columns.",
    },
]

# Axis weights — must sum to 1.0
# Exposure weighted slightly lower because host+adjacent define the junction type;
# exposure defines the performance requirement. Both matter but differently.
AXIS_WEIGHTS = {
    "host_element":     0.35,
    "adjacent_element": 0.35,
    "exposure":         0.30,
}

MATCH_AXES = list(AXIS_WEIGHTS.keys())


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class ContextQuery(BaseModel):
    host_element: str
    adjacent_element: str
    exposure: str

    class Config:
        json_schema_extra = {
            "example": {
                "host_element": "External Wall",
                "adjacent_element": "Slab",
                "exposure": "External"
            }
        }


class MatchResult(BaseModel):
    suggested_detail: str
    confidence: float
    reason: str
    detail_id: Optional[str] = None
    notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Matching logic
# ---------------------------------------------------------------------------

def normalise(value: str) -> str:
    """Case-insensitive, whitespace-safe comparison."""
    return value.strip().lower()


def score_detail(query: ContextQuery, detail: dict) -> tuple[float, list[str]]:
    """
    Score a single detail against the query.
    Returns (confidence_score, list_of_matched_axes).
    """
    matched = []
    score = 0.0

    for axis in MATCH_AXES:
        query_val  = normalise(getattr(query, axis))
        detail_val = normalise(detail[axis])
        if query_val == detail_val:
            score += AXIS_WEIGHTS[axis]
            matched.append(axis)

    return round(score, 2), matched


def build_reason(matched_axes: list[str]) -> str:
    """Human-readable explanation of the confidence score."""
    labels = {
        "host_element":     "host element",
        "adjacent_element": "adjacent element",
        "exposure":         "exposure condition",
    }

    if len(matched_axes) == 3:
        return "Exact match on host, adjacent, and exposure"

    if len(matched_axes) == 0:
        return "No axes matched; result is a low-confidence fallback"

    matched_str = ", ".join(labels[a] for a in matched_axes)
    missing     = [a for a in MATCH_AXES if a not in matched_axes]
    missing_str = " and ".join(labels[a] for a in missing)

    return (
        f"Matched on {matched_str}; "
        f"'{missing_str}' did not match — verify before use"
    )


def find_best_match(query: ContextQuery) -> MatchResult:
    """Score all details and return the highest-scoring one."""
    scored = [
        (score, matched, detail)
        for detail in DETAIL_LIBRARY
        for score, matched in [score_detail(query, detail)]
    ]

    # Sort: descending score, then alphabetical name as stable tie-breaker
    scored.sort(key=lambda x: (-x[0], x[2]["name"]))
    best_score, best_matched, best_detail = scored[0]

    if best_score == 0.0:
        return MatchResult(
            suggested_detail="No suitable detail found",
            confidence=0.0,
            reason="No axes matched any library entry; manual selection required",
        )

    return MatchResult(
        suggested_detail=best_detail["name"],
        confidence=best_score,
        reason=build_reason(best_matched),
        detail_id=best_detail["id"],
        notes=best_detail["notes"],
    )


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.post("/match", response_model=MatchResult)
def match_detail(query: ContextQuery):
    """
    Given a building element context, return the best-matching construction
    detail with a confidence score and plain-English explanation.
    """
    return find_best_match(query)


@app.get("/library")
def list_library():
    """Return the full in-memory detail library."""
    return {"details": DETAIL_LIBRARY, "count": len(DETAIL_LIBRARY)}


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.1.0"}
