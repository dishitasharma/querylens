
import pytest

from app.services.sql_parser import validate_sql


@pytest.mark.parametrize(
    "sql, expected_valid, expected_type",
    [
        (
            "SELECT * FROM customers;",
            True,
            "SELECT",
        ),
        (
            "SELECT customer_id FROM customers WHERE customer_id = 10;",
            True,
            "SELECT",
        ),
        (
            "SELECT 1 UNION SELECT 2;",
            True,
            "UNION",
        ),
        (
            "SELEC * FORM customers;",
            False,
            None,
        ),
        (
            "DROP TABLE customers;",
            False,
            "DROP",
        ),
        (
            "DELETE FROM customers;",
            False,
            "DELETE",
        ),
        (
            "UPDATE customers SET name = 'Test';",
            False,
            "UPDATE",
        ),
        (
            "INSERT INTO customers VALUES (1, 'Test');",
            False,
            "INSERT",
        ),
        (
            "SELECT 1; SELECT 2;",
            False,
            None,
        ),
        (
            "",
            False,
            None,
        ),
        (
            "SELECT * FROM customers FOR UPDATE;",
            False,
            "SELECT",
        ),
    ],
)
def test_validate_sql(sql, expected_valid, expected_type):

    result = validate_sql(sql)

    assert result["valid"] == expected_valid
    assert result["statement_type"] == expected_type


def test_empty_whitespace_query():

    result = validate_sql("   ")

    assert result["valid"] is False
    assert result["message"] == "SQL query cannot be empty."


def test_valid_query_returns_success_message():

    result = validate_sql("SELECT 1;")

    assert result["valid"] is True
    assert result["message"] == "SQL query parsed successfully."
