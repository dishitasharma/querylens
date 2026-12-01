
from unittest import result

import pytest
import psycopg
from unittest.mock import MagicMock, patch

from app.services.benchmark_service import (
    validate_repetitions,
    validate_benchmark_tables,
    validate_benchmark_functions,
    validate_benchmark_request,
    run_single_benchmark,
    run_benchmark,
    validate_benchmark_ast,
)


@pytest.mark.parametrize(
    "repetitions, expected_valid",
    [
        (1, True),
        (2, True),
        (3, True),
        (0, False),
        (4, False),
        (100, False),
        ("3", False),
        (True, False),
        (None, False),
    ],
)
def test_validate_repetitions(repetitions, expected_valid):
    result = validate_repetitions(repetitions)
    assert result["valid"] is expected_valid



@pytest.mark.parametrize(
    "sql, expected_valid",
    [
        ("SELECT * FROM public.querylens_demo_customers", True),
        ("SELECT * FROM querylens_demo_customers", False),
        ("SELECT * FROM public.users", False),
        ("SELECT * FROM other_schema.querylens_demo_customers", False),
        ("SELECT 1", False),
        (
            "SELECT * FROM public.querylens_demo_customers "
            "JOIN public.users ON true",
            False,
        ),
        (
            "WITH x AS (SELECT * FROM public.querylens_demo_customers) "
            "SELECT * FROM x",
            False,
        ),
        (
            "SELECT * FROM public.querylens_demo_customers "
            "WHERE customer_id IN "
            "(SELECT customer_id FROM public.querylens_demo_customers)",
            False,
        ),
        (
            "SELECT * FROM public.querylens_demo_customers FOR UPDATE",
            False,
        ),
        (
            "SELECT * INTO public.test_copy FROM public.querylens_demo_customers",
            False,
        ),
        (
            "SELECT * FROM public.querylens_demo_customers TABLESAMPLE SYSTEM (10)",
            False,
        ),
    ],
)
def test_validate_benchmark_tables(sql, expected_valid):
    result = validate_benchmark_tables(sql)
    assert result["valid"] is expected_valid



@pytest.mark.parametrize(
    "sql, expected_valid",
    [
        # Approved functions
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", True),
        ("SELECT UPPER(customer_name) FROM public.querylens_demo_customers", True),
        ("SELECT LOWER(customer_name) FROM public.querylens_demo_customers", True),
        ("SELECT NOW() FROM public.querylens_demo_customers", True),

        # Unapproved anonymous functions
        ("SELECT pg_sleep(10) FROM public.querylens_demo_customers", False),
        ("SELECT random() FROM public.querylens_demo_customers", False),
        (
            "SELECT set_config('statement_timeout', '0', false) "
            "FROM public.querylens_demo_customers",
            False,
        ),
        (
            "SELECT nextval('some_sequence') "
            "FROM public.querylens_demo_customers",
            False,
        ),
        (
            "SELECT current_setting('statement_timeout') "
            "FROM public.querylens_demo_customers",
            False,
        ),

        # Schema-qualified function calls
        (
            "SELECT pg_catalog.pg_sleep(1) "
            "FROM public.querylens_demo_customers",
            False,
        ),
    ],
)
def test_validate_benchmark_functions(sql, expected_valid):
    result = validate_benchmark_functions(sql)
    assert result["valid"] is expected_valid

@pytest.mark.parametrize(
    "sql, repetitions, expected_valid",
    [
        # Basic queries
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", 3, True),
        ("SELECT * FROM public.querylens_demo_customers", 3, True),

        # Approved functions
        ("SELECT UPPER(customer_name) FROM public.querylens_demo_customers", 3, True),

        # Filters
        (
            "SELECT customer_id FROM public.querylens_demo_customers "
            "WHERE status = 'rare'",
            3,
            True,
        ),
        (
            "SELECT customer_id FROM public.querylens_demo_customers "
            "WHERE customer_id > 100",
            3,
            True,
        ),

        # Expressions
        (
            "SELECT CAST(customer_id AS TEXT) "
            "FROM public.querylens_demo_customers",
            3,
            True,
        ),
        (
            "SELECT customer_id + 1 "
            "FROM public.querylens_demo_customers",
            3,
            True,
        ),

        # Sorting and limits
        (
            "SELECT customer_name FROM public.querylens_demo_customers "
            "ORDER BY customer_id LIMIT 10",
            3,
            True,
        ),

        # Invalid requests
        ("SELECT * FROM public.users", 3, False),
        ("SELECT pg_sleep(10) FROM public.querylens_demo_customers", 3, False),
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", 10, False),
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", 0, False),
    ],
)
def test_validate_benchmark_request(sql, repetitions, expected_valid):
    result = validate_benchmark_request(sql, repetitions)
    assert result["valid"] is expected_valid


@patch("app.services.benchmark_service.get_readonly_database_connection")
def test_run_single_benchmark_success(mock_connection):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = (
        [
            {
                "Plan": {
                    "Node Type": "Seq Scan",
                    "Shared Hit Blocks": 100,
                    "Shared Read Blocks": 20,
                    "Shared Dirtied Blocks": 5,
                    "Shared Written Blocks": 2,
                },
                "Execution Time": 1.25,
                "Planning Time": 0.50,
            }
        ],
    )

    mock_connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

    result = run_single_benchmark(
        "SELECT * FROM public.querylens_demo_customers"
    )

    assert result["success"] is True
    assert "execution_plan" in result
    assert result["execution_time_ms"] == 1.25
    assert result["planning_time_ms"] == 0.50

    assert result["buffer_metrics"]["shared_hit_blocks"] == 100
    assert result["buffer_metrics"]["shared_read_blocks"] == 20
    assert result["buffer_metrics"]["shared_dirtied_blocks"] == 5
    assert result["buffer_metrics"]["shared_written_blocks"] == 2
    mock_cursor.execute.assert_any_call(
        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "
        "SELECT * FROM public.querylens_demo_customers"
    )


@patch("app.services.benchmark_service.get_readonly_database_connection")
def test_run_single_benchmark_database_error(mock_connection):
    mock_connection.side_effect = psycopg.Error("Database error")

    result = run_single_benchmark(
        "SELECT * FROM public.querylens_demo_customers"
    )

    assert result["success"] is False
    assert result["message"] == "Unable to execute the benchmark query."

@patch("app.services.benchmark_service.get_readonly_database_connection")
def test_run_single_benchmark_rejects_unapproved_function(mock_connection):
    result = run_single_benchmark(
        "SELECT pg_sleep(10) FROM public.querylens_demo_customers"
    )

    assert result["success"] is False
    assert result["message"] == (
        "Function 'PG_SLEEP(10)' is not approved for benchmarking."
    )
    mock_connection.assert_not_called()

@patch("app.services.benchmark_service._run_single_benchmark_validated")
def test_run_benchmark_success(mock_single_benchmark):
    mock_single_benchmark.side_effect = [
        {
            "success": True,
            "execution_time_ms": 10.0,
            "planning_time_ms": 1.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
            "buffer_metrics": {
                "shared_hit_blocks": 100,
                "shared_read_blocks": 20,
                "shared_dirtied_blocks": 5,
                "shared_written_blocks": 2,
            },
        },
        {
            "success": True,
            "execution_time_ms": 20.0,
            "planning_time_ms": 2.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
            "buffer_metrics": {
                "shared_hit_blocks": 100,
                "shared_read_blocks": 20,
                "shared_dirtied_blocks": 5,
                "shared_written_blocks": 2,
            },
        },
        {
            "success": True,
            "execution_time_ms": 15.0,
            "planning_time_ms": 1.5,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
            "buffer_metrics": {
                "shared_hit_blocks": 100,
                "shared_read_blocks": 20,
                "shared_dirtied_blocks": 5,
                "shared_written_blocks": 2,
            },
        },
    ]

    result = run_benchmark(
        "SELECT * FROM public.querylens_demo_customers",
        repetitions=3,
    )

    assert result["success"] is True
    assert result["repetitions"] == 3
    assert result["execution_times_ms"] == [10.0, 20.0, 15.0]
    assert result["minimum_execution_time_ms"] == 10.0
    assert result["maximum_execution_time_ms"] == 20.0
    assert result["median_execution_time_ms"] == 15.0
    assert result["total_buffer_metrics"] == {
        "shared_hit_blocks": 300,
        "shared_read_blocks": 60,
        "shared_dirtied_blocks": 15,
        "shared_written_blocks": 6,
    }
    assert len(result["execution_plans"]) == 3
    assert mock_single_benchmark.call_count == 3


@patch("app.services.benchmark_service._run_single_benchmark_validated")
def test_run_benchmark_stops_when_single_run_fails(mock_single_benchmark):
    mock_single_benchmark.side_effect = [
        {
            "success": True,
            "execution_time_ms": 10.0,
            "planning_time_ms": 1.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
            "buffer_metrics": {
                "shared_hit_blocks": 100,
                "shared_read_blocks": 20,
                "shared_dirtied_blocks": 5,
                "shared_written_blocks": 2,
            },
        },
        {
            "success": False,
            "message": "Unable to execute the benchmark query.",
        },
    ]

    result = run_benchmark(
        "SELECT * FROM public.querylens_demo_customers",
        repetitions=3,
    )

    assert result["success"] is False
    assert result["message"] == "Unable to execute the benchmark query."
    assert mock_single_benchmark.call_count == 2

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM public.querylens_demo_customers "
        "WHERE status ILIKE '%rare%'",

        "SELECT DISTINCT status "
        "FROM public.querylens_demo_customers",

        "SELECT CASE WHEN customer_id > 10 THEN 'A' ELSE 'B' END "
        "FROM public.querylens_demo_customers",

        "SELECT customer_id FROM public.querylens_demo_customers "
        "WHERE customer_id BETWEEN 1 AND 10",

        "SELECT customer_id FROM public.querylens_demo_customers "
        "WHERE customer_id IN (1, 2, 3)",

        "SELECT customer_id FROM public.querylens_demo_customers "
        "OFFSET 10",
    ],
)
def test_validate_benchmark_ast_accepts_supported_constructs(sql):
    result = validate_benchmark_ast(sql)

    assert result["valid"] is True


def test_validate_benchmark_ast_rejects_current_user():
    sql = (
        "SELECT CURRENT_USER "
        "FROM public.querylens_demo_customers"
    )

    result = validate_benchmark_ast(sql)

    assert result["valid"] is False
    assert "CurrentUser" in result["unsupported_nodes"]


def test_validate_benchmark_ast_rejects_exists_subquery():
    sql = (
        "SELECT EXISTS ("
        "SELECT 1 FROM public.querylens_demo_customers"
        ")"
    )

    result = validate_benchmark_ast(sql)

    assert result["valid"] is False
    assert "Exists" in result["unsupported_nodes"]

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT CAST(customer_id AS TEXT) "
        "FROM public.querylens_demo_customers",

        "SELECT CAST(customer_id AS BIGINT) "
        "FROM public.querylens_demo_customers",

        "SELECT CAST(customer_id AS NUMERIC) "
        "FROM public.querylens_demo_customers",
    ],
)
def test_validate_benchmark_ast_accepts_builtin_cast_types(sql):
    result = validate_benchmark_ast(sql)

    assert result["valid"] is True


def test_validate_benchmark_ast_rejects_user_defined_cast_type():
    sql = (
        "SELECT CAST(customer_id AS public.custom_type) "
        "FROM public.querylens_demo_customers"
    )

    result = validate_benchmark_ast(sql)

    assert result["valid"] is False
    assert "UnsupportedCastType" in result["unsupported_nodes"]