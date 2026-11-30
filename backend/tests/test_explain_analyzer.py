import psycopg
from unittest.mock import MagicMock, patch

from app.services.explain_analyzer import get_execution_plan


def test_get_execution_plan_success():
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    expected_plan = [
        {
            "Plan": {
                "Node Type": "Result",
                "Startup Cost": 0.00,
                "Total Cost": 0.01,
                "Plan Rows": 1,
                "Plan Width": 4,
            }
        }
    ]

    mock_cursor.fetchone.return_value = (expected_plan,)
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    with patch(
        "app.services.explain_analyzer.get_readonly_database_connection"
    ) as mock_db:
        mock_db.return_value.__enter__.return_value = mock_connection

        result = get_execution_plan("SELECT 1")

    assert result["success"] is True
    assert result["execution_plan"] == expected_plan
    assert result["message"] == "Execution plan generated successfully."


def test_get_execution_plan_empty_result():
    mock_connection = MagicMock()
    mock_cursor = MagicMock()

    mock_cursor.fetchone.return_value = None
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

    with patch(
        "app.services.explain_analyzer.get_readonly_database_connection"
    ) as mock_db:
        mock_db.return_value.__enter__.return_value = mock_connection

        result = get_execution_plan("SELECT 1")

    assert result["success"] is False
    assert result["execution_plan"] is None
    assert result["message"] == (
        "PostgreSQL did not return an execution plan."
    )


def test_get_execution_plan_database_error():
    with patch(
        "app.services.explain_analyzer.get_readonly_database_connection",
        side_effect=psycopg.OperationalError(
            "Database connection failed"
        ),
    ):
        result = get_execution_plan("SELECT 1")

    assert result["success"] is False
    assert result["execution_plan"] is None
    assert result["message"] == (
        "Unable to generate the PostgreSQL execution plan."
    )

def test_get_execution_plan_unexpected_error():
    with patch(
        "app.services.explain_analyzer.get_readonly_database_connection",
        side_effect=RuntimeError("Unexpected application error"),
    ):
        result = get_execution_plan("SELECT 1")

    assert result["success"] is False
    assert result["execution_plan"] is None
    assert result["message"] == (
        "An unexpected error occurred while analyzing the query."
    )