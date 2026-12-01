from unittest.mock import MagicMock, patch

from app.services.index_advisor import (
    analyze_index_coverage,
    find_indexes_for_column,
    get_table_indexes,
    get_table_schemas,
)


@patch("app.services.index_advisor.get_readonly_database_connection")
def test_get_table_indexes_success(mock_connection):
    mock_cursor = MagicMock()

    mock_cursor.fetchall.return_value = [
        (
            "public",
            "querylens_demo_customers",
            "idx_querylens_demo_customers_status",
            "btree",
            False,
            False,
            ["status"],
            [],
            False,
            "CREATE INDEX idx_querylens_demo_customers_status "
            "ON public.querylens_demo_customers USING btree (status)",
        )
    ]

    mock_connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

    result = get_table_indexes(
        "public",
        "querylens_demo_customers",
    )

    assert result["success"] is True
    assert result["total_indexes"] == 1

    index = result["indexes"][0]

    assert index["index_name"] == "idx_querylens_demo_customers_status"
    assert index["index_type"] == "btree"
    assert index["indexed_columns"] == ["status"]
    assert index["is_primary"] is False


@patch("app.services.index_advisor.get_readonly_database_connection")
def test_get_table_indexes_empty(mock_connection):
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []

    mock_connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

    result = get_table_indexes(
        "public",
        "nonexistent_table",
    )

    assert result["success"] is True
    assert result["total_indexes"] == 0
    assert result["indexes"] == []


@patch("app.services.index_advisor.get_readonly_database_connection")
def test_get_table_indexes_database_error(mock_connection):
    import psycopg

    mock_connection.side_effect = psycopg.Error("Database unavailable")

    result = get_table_indexes(
        "public",
        "querylens_demo_customers",
    )

    assert result["success"] is False
    assert result["total_indexes"] == 0
    assert result["indexes"] == []

def test_find_existing_index_for_column():
    indexes = [
        {
            "index_name": "idx_customers_status",
            "indexed_columns": ["status"],
        },
        {
            "index_name": "customers_pkey",
            "indexed_columns": ["customer_id"],
        },
    ]

    result = find_indexes_for_column(indexes, "status")

    assert len(result) == 1
    assert result[0]["index_name"] == "idx_customers_status"


def test_find_primary_key_index():
    indexes = [
        {
            "index_name": "customers_pkey",
            "indexed_columns": ["customer_id"],
            "is_primary": True,
        },
    ]

    result = find_indexes_for_column(indexes, "customer_id")

    assert len(result) == 1
    assert result[0]["is_primary"] is True


def test_no_matching_index():
    indexes = [
        {
            "index_name": "idx_customers_status",
            "indexed_columns": ["status"],
        },
    ]

    result = find_indexes_for_column(indexes, "customer_name")

    assert result == []


def test_invalid_index_input():
    assert find_indexes_for_column(None, "status") == []
    assert find_indexes_for_column([], "") == []
    assert find_indexes_for_column([], None) == []

def test_btree_index_supports_equality_filter():
    indexes = [
        {
            "index_name": "idx_customers_status",
            "index_type": "btree",
            "indexed_columns": ["status"],
            "is_partial": False,
        }
    ]

    result = analyze_index_coverage(
        indexes, "status", "equality"
    )

    assert result["success"] is True
    assert result["has_matching_index"] is True
    assert result["matching_indexes"][0]["index_name"] == "idx_customers_status"


def test_btree_index_supports_range_filter():
    indexes = [
        {
            "index_name": "idx_customers_age",
            "index_type": "btree",
            "indexed_columns": ["age"],
            "is_partial": False,
        }
    ]

    result = analyze_index_coverage(
        indexes, "age", "range"
    )

    assert result["has_matching_index"] is True


def test_composite_index_matches_leading_column():
    indexes = [
        {
            "index_name": "idx_status_name",
            "index_type": "btree",
            "indexed_columns": ["status", "customer_name"],
            "is_partial": False,
        }
    ]

    result = analyze_index_coverage(
        indexes, "status", "equality"
    )

    assert result["has_matching_index"] is True


def test_composite_index_does_not_match_nonleading_column():
    indexes = [
        {
            "index_name": "idx_status_name",
            "index_type": "btree",
            "indexed_columns": ["status", "customer_name"],
            "is_partial": False,
        }
    ]

    result = analyze_index_coverage(
        indexes, "customer_name", "equality"
    )

    assert result["has_matching_index"] is False


def test_partial_index_is_not_automatically_matched():
    indexes = [
        {
            "index_name": "idx_active_customers",
            "index_type": "btree",
            "indexed_columns": ["status"],
            "is_partial": True,
        }
    ]

    result = analyze_index_coverage(
        indexes, "status", "equality"
    )

    assert result["has_matching_index"] is False

def test_get_table_schemas_finds_one_schema():
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = [
        ("public", "querylens_demo_customers")
    ]

    with patch(
        "app.services.index_advisor.get_readonly_database_connection",
        return_value=mock_connection,
    ):
        result = get_table_schemas("querylens_demo_customers")

    assert result["success"] is True
    assert result["total_matches"] == 1
    assert result["tables"][0]["schema_name"] == "public"


def test_get_table_schemas_finds_multiple_schemas():
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = [
        ("public", "customers"),
        ("sales", "customers"),
    ]

    with patch(
        "app.services.index_advisor.get_readonly_database_connection",
        return_value=mock_connection,
    ):
        result = get_table_schemas("customers")

    assert result["success"] is True
    assert result["total_matches"] == 2
    assert result["tables"][0]["schema_name"] == "public"
    assert result["tables"][1]["schema_name"] == "sales"


def test_get_table_schemas_when_table_does_not_exist():
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor
    mock_cursor.fetchall.return_value = []

    with patch(
        "app.services.index_advisor.get_readonly_database_connection",
        return_value=mock_connection,
    ):
        result = get_table_schemas("missing_table")

    assert result["success"] is True
    assert result["total_matches"] == 0
    assert result["tables"] == []