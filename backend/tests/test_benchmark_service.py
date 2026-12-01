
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
    ],
)
def test_validate_benchmark_tables(sql, expected_valid):
    result = validate_benchmark_tables(sql)
    assert result["valid"] is expected_valid


@pytest.mark.parametrize(
    "sql, expected_valid",
    [
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", True),
        ("SELECT UPPER(customer_name) FROM public.querylens_demo_customers", True),
        ("SELECT LOWER(customer_name) FROM public.querylens_demo_customers", True),
        ("SELECT NOW() FROM public.querylens_demo_customers", True),
        ("SELECT pg_sleep(10) FROM public.querylens_demo_customers", False),
        ("SELECT random() FROM public.querylens_demo_customers", False),
    ],
)
def test_validate_benchmark_functions(sql, expected_valid):
    result = validate_benchmark_functions(sql)
    assert result["valid"] is expected_valid


@pytest.mark.parametrize(
    "sql, repetitions, expected_valid",
    [
        ("SELECT COUNT(*) FROM public.querylens_demo_customers", 3, True),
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
        [{"Plan": {"Node Type": "Seq Scan"}, "Execution Time": 1.25}],
    )

    mock_connection.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = mock_cursor

    result = run_single_benchmark(
        "SELECT * FROM public.querylens_demo_customers"
    )

    assert result["success"] is True
    assert "execution_plan" in result
    assert result["execution_time_ms"] == 1.25
    assert result["planning_time_ms"] is None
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


@patch("app.services.benchmark_service.run_single_benchmark")
def test_run_benchmark_success(mock_single_benchmark):
    mock_single_benchmark.side_effect = [
        {
            "success": True,
            "execution_time_ms": 10.0,
            "planning_time_ms": 1.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
        },
        {
            "success": True,
            "execution_time_ms": 20.0,
            "planning_time_ms": 2.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
        },
        {
            "success": True,
            "execution_time_ms": 15.0,
            "planning_time_ms": 1.5,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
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
    assert len(result["execution_plans"]) == 3
    assert mock_single_benchmark.call_count == 3


@patch("app.services.benchmark_service.run_single_benchmark")
def test_run_benchmark_stops_when_single_run_fails(mock_single_benchmark):
    mock_single_benchmark.side_effect = [
        {
            "success": True,
            "execution_time_ms": 10.0,
            "planning_time_ms": 1.0,
            "execution_plan": [{"Plan": {"Node Type": "Seq Scan"}}],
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
