
from datetime import datetime
from unittest.mock import MagicMock, patch

import psycopg

from app.services.table_statistics import get_table_statistics


@patch("app.services.table_statistics.get_readonly_database_connection")
def test_get_table_statistics_success(mock_connection):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.return_value.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    mock_cursor.fetchone.return_value = (
        "public",
        "customers",
        20000,
        0,
        2,
        20000,
        5,
        100,
        None,
        None,
        datetime(2026, 11, 30),
        None,
        1875968,
    )

    result = get_table_statistics("public", "customers")

    assert result["success"] is True
    assert result["statistics"]["live_rows"] == 20000
    assert result["statistics"]["dead_rows"] == 0
    assert result["statistics"]["sequential_scans"] == 2
    assert result["statistics"]["index_scans"] == 5
    assert result["statistics"]["total_size_bytes"] == 1875968
    assert result["message"] == "Table statistics retrieved successfully."


@patch("app.services.table_statistics.get_readonly_database_connection")
def test_get_table_statistics_table_not_found(mock_connection):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_connection.return_value.__enter__.return_value = mock_conn
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    mock_cursor.fetchone.return_value = None

    result = get_table_statistics("public", "missing_table")

    assert result["success"] is False
    assert result["statistics"] is None
    assert result["message"] == "Table statistics were not found."


@patch("app.services.table_statistics.get_readonly_database_connection")
def test_get_table_statistics_database_error(mock_connection):
    mock_connection.side_effect = psycopg.OperationalError(
        "Database connection failed."
    )

    result = get_table_statistics("public", "customers")

    assert result["success"] is False
    assert result["statistics"] is None
    assert result["message"] == "Unable to retrieve table statistics."


@patch("app.services.table_statistics.get_readonly_database_connection")
def test_get_table_statistics_unexpected_error(mock_connection):
    mock_connection.side_effect = RuntimeError("Unexpected failure.")

    result = get_table_statistics("public", "customers")

    assert result["success"] is False
    assert result["statistics"] is None
    assert (
        result["message"]
        == "An unexpected error occurred while retrieving table statistics."
    )
