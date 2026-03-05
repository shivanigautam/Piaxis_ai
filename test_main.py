"""
Unit tests for PiAxis Context Matching Tool
Run with: pytest test_main.py -v
"""

import pytest
from main import find_best_match, score_detail, build_reason, ContextQuery, DETAIL_LIBRARY


# ---------------------------------------------------------------------------
# Test: score_detail
# ---------------------------------------------------------------------------

def test_exact_match_scores_1():
    query = ContextQuery(host_element="External Wall", adjacent_element="Slab", exposure="External")
    detail = DETAIL_LIBRARY[0]  # D001 — exact match
    score, matched = score_detail(query, detail)
    assert score == 1.0
    assert len(matched) == 3

def test_two_axis_match_scores_0_7():
    query = ContextQuery(host_element="External Wall", adjacent_element="Slab", exposure="Internal")
    detail = DETAIL_LIBRARY[0]  # D001 — host + adjacent match, exposure doesn't
    score, matched = score_detail(query, detail)
    assert score == 0.70
    assert "host_element" in matched
    assert "adjacent_element" in matched
    assert "exposure" not in matched

def test_one_axis_match_scores_0_3():
    query = ContextQuery(host_element="Roof Truss", adjacent_element="Window", exposure="External")
    detail = DETAIL_LIBRARY[0]  # D001 — only exposure matches
    score, matched = score_detail(query, detail)
    assert score == 0.30
    assert matched == ["exposure"]

def test_no_match_scores_0():
    query = ContextQuery(host_element="Roof Truss", adjacent_element="Window", exposure="Internal")
    detail = DETAIL_LIBRARY[0]  # D001 — nothing matches
    score, matched = score_detail(query, detail)
    assert score == 0.0
    assert matched == []


# ---------------------------------------------------------------------------
# Test: case insensitivity
# ---------------------------------------------------------------------------

def test_case_insensitive_match():
    query = ContextQuery(host_element="external wall", adjacent_element="SLAB", exposure="external")
    result = find_best_match(query)
    assert result.confidence == 1.0
    assert result.detail_id == "D001"

def test_whitespace_insensitive_match():
    query = ContextQuery(host_element="  External Wall  ", adjacent_element="Slab", exposure="External")
    result = find_best_match(query)
    assert result.confidence == 1.0


# ---------------------------------------------------------------------------
# Test: find_best_match
# ---------------------------------------------------------------------------

def test_exact_match_returns_correct_detail():
    query = ContextQuery(host_element="External Wall", adjacent_element="Slab", exposure="External")
    result = find_best_match(query)
    assert result.suggested_detail == "External Wall-Slab Junction Waterproofing"
    assert result.confidence == 1.0
    assert result.detail_id == "D001"

def test_partial_match_still_returns_result():
    query = ContextQuery(host_element="External Wall", adjacent_element="Slab", exposure="Internal")
    result = find_best_match(query)
    assert result.confidence == 0.70
    assert "did not match" in result.reason

def test_no_match_returns_zero_confidence():
    query = ContextQuery(host_element="Floating Deck", adjacent_element="Skylight", exposure="Underwater")
    result = find_best_match(query)
    assert result.confidence == 0.0
    assert result.suggested_detail == "No suitable detail found"

def test_internal_wall_slab_match():
    query = ContextQuery(host_element="Internal Wall", adjacent_element="Slab", exposure="Internal")
    result = find_best_match(query)
    assert result.detail_id == "D002"
    assert result.confidence == 1.0

def test_parapet_match():
    query = ContextQuery(host_element="Parapet Wall", adjacent_element="Slab", exposure="External")
    result = find_best_match(query)
    assert result.detail_id == "D003"
    assert result.confidence == 1.0


# ---------------------------------------------------------------------------
# Test: build_reason
# ---------------------------------------------------------------------------

def test_reason_exact_match():
    reason = build_reason(["host_element", "adjacent_element", "exposure"])
    assert reason == "Exact match on host, adjacent, and exposure"

def test_reason_no_match():
    reason = build_reason([])
    assert "low-confidence" in reason

def test_reason_partial_match_mentions_missing():
    reason = build_reason(["host_element", "adjacent_element"])
    assert "exposure condition" in reason
    assert "did not match" in reason

def test_reason_single_match():
    reason = build_reason(["exposure"])
    assert "exposure condition" in reason
    assert "host element" in reason
    assert "adjacent element" in reason


# ---------------------------------------------------------------------------
# Test: result always has reason string
# ---------------------------------------------------------------------------

def test_result_always_has_reason():
    queries = [
        ContextQuery(host_element="External Wall", adjacent_element="Slab", exposure="External"),
        ContextQuery(host_element="Column", adjacent_element="Slab", exposure="Internal"),
        ContextQuery(host_element="Unknown", adjacent_element="Unknown", exposure="Unknown"),
    ]
    for q in queries:
        result = find_best_match(q)
        assert result.reason is not None
        assert len(result.reason) > 0
