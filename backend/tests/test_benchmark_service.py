
import pytest

from app.services.benchmark_service import (
    validate_repetitions,
    validate_benchmark_tables,
    validate_benchmark_functions,
    validate_benchmark_request,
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
