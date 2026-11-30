
from app.services.recommendation_engine import (
    classify_filter_condition,
    generate_recommendations,
)


def test_invalid_findings():
    result = generate_recommendations(None)

    assert result["success"] is False
    assert result["total_recommendations"] == 0


def test_empty_findings():
    result = generate_recommendations([])

    assert result["success"] is True
    assert result["total_recommendations"] == 0


def test_generate_sequential_scan_recommendation():
    findings = [
        {
            "type": "sequential_scan",
            "filter_condition": "status = 'active'",
            "estimated_rows": 50000,
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["category"] == "indexing"
    assert recommendation["priority"] == "medium"
    assert recommendation["confidence"] == "medium"
    assert "index" in recommendation["title"].lower()


def test_sequential_scan_without_filter():
    findings = [
        {
            "type": "sequential_scan",
            "filter_condition": None,
            "estimated_rows": 50000,
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 0


def test_generate_disk_sort_recommendation():
    findings = [
        {
            "type": "sort_operation",
            "severity": "warning",
            "sort_method": "external merge",
            "sort_space_type": "Disk",
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["category"] == "sorting"
    assert recommendation["priority"] == "high"
    assert recommendation["confidence"] == "medium"


def test_generate_nested_loop_recommendation():
    findings = [
        {
            "type": "join_operation",
            "title": "Nested Loop detected",
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["category"] == "joins"
    assert recommendation["priority"] == "medium"


def test_generate_hash_join_recommendation():
    findings = [
        {
            "type": "join_operation",
            "title": "Hash Join detected",
            "hash_batches": 4,
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["category"] == "joins"
    assert recommendation["priority"] == "high"


def test_generate_merge_join_recommendation():
    findings = [
        {
            "type": "join_operation",
            "title": "Merge Join detected",
            "sort_keys": ["customers.id"],
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["category"] == "joins"
    assert recommendation["priority"] == "low"


def test_ignore_unknown_finding_type():
    findings = [
        {
            "type": "unknown_operation",
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 0


def test_ignore_invalid_finding_entries():
    findings = [
        None,
        "invalid",
        123,
        {},
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 0


def test_multiple_recommendations():
    findings = [
        {
            "type": "sequential_scan",
            "filter_condition": "status = 'active'",
            "estimated_rows": 50000,
        },
        {
            "type": "sort_operation",
            "severity": "warning",
            "sort_method": "external merge",
            "sort_space_type": "Disk",
        },
        {
            "type": "join_operation",
            "title": "Hash Join detected",
            "hash_batches": 4,
        },
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 3


def test_hash_join_with_single_batch_has_medium_priority():
    findings = [
        {
            "type": "join_operation",
            "title": "Hash Join detected",
            "hash_batches": 1,
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["priority"] == "medium"


def test_hash_join_without_batch_information_has_medium_priority():
    findings = [
        {
            "type": "join_operation",
            "title": "Hash Join detected",
        }
    ]

    result = generate_recommendations(findings)

    assert result["success"] is True
    assert result["total_recommendations"] == 1

    recommendation = result["recommendations"][0]

    assert recommendation["priority"] == "medium"
    assert recommendation["confidence"] == "medium"

def test_classify_equality_filter():
    assert classify_filter_condition("(status = 'rare'::text)") == "equality"


def test_classify_range_filter():
    assert classify_filter_condition("(age > 25)") == "range"


def test_classify_leading_wildcard_like():
    assert (
        classify_filter_condition("(customer_name ~~ '%Customer%'::text)")
        == "leading_wildcard_like"
    )


def test_classify_leading_underscore_like():
    assert (
        classify_filter_condition("(customer_name ~~ '_Customer%'::text)")
        == "leading_wildcard_like"
    )


def test_classify_regular_like():
    assert (
        classify_filter_condition("(customer_name ~~ 'Customer%'::text)")
        == "like_pattern"
    )


def test_classify_unknown_filter():
    assert classify_filter_condition(None) == "unknown"
    assert classify_filter_condition("") == "unknown"

def test_leading_wildcard_recommends_trigram_index():
    findings = [{
        "type": "sequential_scan",
        "filter_condition": "(customer_name ~~ '%Customer%'::text)",
        "estimated_rows": 1000,
    }]

    result = generate_recommendations(findings)
    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Investigate pattern-matching indexes"
    assert "pg_trgm" in recommendation["suggested_action"]
    assert recommendation["confidence"] == "medium"


def test_equality_filter_recommends_btree_review():
    findings = [{
        "type": "sequential_scan",
        "filter_condition": "(status = 'rare'::text)",
        "estimated_rows": 20,
    }]

    result = generate_recommendations(findings)
    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Review B-tree indexing opportunities"
    assert "B-tree" in recommendation["suggested_action"]


def test_range_filter_recommends_btree_review():
    findings = [{
        "type": "sequential_scan",
        "filter_condition": "(age > 25)",
        "estimated_rows": 500,
    }]

    result = generate_recommendations(findings)
    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Review B-tree indexing opportunities"


def test_regular_like_recommends_pattern_review():
    findings = [{
        "type": "sequential_scan",
        "filter_condition": "(customer_name ~~ 'Customer%'::text)",
        "estimated_rows": 500,
    }]

    result = generate_recommendations(findings)
    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Review LIKE pattern indexing"