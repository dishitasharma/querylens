from unittest.mock import patch
from app.services.recommendation_engine import (
    classify_filter_condition,
    extract_filter_column,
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

def test_extract_filter_column_equality():
    assert extract_filter_column("(status = 'rare'::text)") == "status"


def test_extract_filter_column_range():
    assert extract_filter_column("(age > 25)") == "age"


def test_extract_filter_column_qualified():
    assert extract_filter_column('("c"."status" = \'rare\'::text)') == "status"


def test_extract_filter_column_unsupported_expression():
    assert extract_filter_column("(lower(customer_name) = 'x')") is None
    assert extract_filter_column(None) is None

def test_sequential_scan_with_existing_matching_index():
    findings = [{
        "type": "sequential_scan",
        "schema_name": "public",
        "relation_name": "querylens_demo_customers",
        "filter_condition": "(status = 'rare'::text)",
        "estimated_rows": 20,
    }]

    existing_indexes = {
        "success": True,
        "indexes": [
            {
                "index_name": "idx_customers_status",
                "index_type": "btree",
                "indexed_columns": ["status"],
                "is_partial": False,
            }
        ],
    }

    with patch(
        "app.services.recommendation_engine.get_table_indexes",
        return_value=existing_indexes,
    ):
        result = generate_recommendations(findings)

    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Existing index may cover this filter"
    assert recommendation["priority"] == "low"
    assert recommendation["index_coverage"]["status"] == "covered"
    assert "idx_customers_status" in recommendation["index_coverage"]["matching_indexes"]


def test_sequential_scan_without_matching_index():
    findings = [{
        "type": "sequential_scan",
        "schema_name": "public",
        "relation_name": "querylens_demo_customers",
        "filter_condition": "(status = 'rare'::text)",
        "estimated_rows": 20,
    }]

    existing_indexes = {
        "success": True,
        "indexes": [
            {
                "index_name": "idx_customers_id",
                "index_type": "btree",
                "indexed_columns": ["customer_id"],
                "is_partial": False,
            }
        ],
    }

    with patch(
        "app.services.recommendation_engine.get_table_indexes",
        return_value=existing_indexes,
    ):
        result = generate_recommendations(findings)

    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Review B-tree indexing opportunities"
    assert recommendation["index_coverage"]["status"] == "not_covered"
    assert "No suitable non-partial B-tree index" in recommendation["suggested_action"]


def test_sequential_scan_when_index_metadata_is_unavailable():
    findings = [{
        "type": "sequential_scan",
        "schema_name": "public",
        "relation_name": "querylens_demo_customers",
        "filter_condition": "(status = 'rare'::text)",
        "estimated_rows": 20,
    }]

    failed_index_lookup = {
        "success": False,
        "indexes": [],
        "message": "Unable to retrieve table index information.",
    }

    with patch(
        "app.services.recommendation_engine.get_table_indexes",
        return_value=failed_index_lookup,
    ):
        result = generate_recommendations(findings)

    recommendation = result["recommendations"][0]

    assert recommendation["title"] == "Review B-tree indexing opportunities"
    assert recommendation["index_coverage"]["status"] == "not_assessed"
    assert recommendation["priority"] == "medium"