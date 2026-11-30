
import logging

import psycopg

from app.database import get_readonly_database_connection


logger = logging.getLogger(__name__)


def get_execution_plan(sql: str) -> dict:
    """
    Retrieve the PostgreSQL execution plan for a SQL query.

    Uses EXPLAIN without ANALYZE, so the submitted query
    is planned but not executed.
    """

    explain_query = f"EXPLAIN (FORMAT JSON) {sql}"

    try:
        with get_readonly_database_connection() as connection:

            # Start a read-only transaction.
            connection.execute("SET TRANSACTION READ ONLY")

            with connection.cursor() as cursor:

                # Limit statement execution to five seconds.
                cursor.execute(
                    "SET LOCAL statement_timeout = '5000ms'"
                )

                cursor.execute(explain_query)

                result = cursor.fetchone()

                if result is None:
                    return {
                        "success": False,
                        "execution_plan": None,
                        "message": "PostgreSQL did not return an execution plan."
                    }

                return {
                    "success": True,
                    "execution_plan": result[0],
                    "message": "Execution plan generated successfully."
                }

    except psycopg.Error:
        logger.exception(
            "PostgreSQL error occurred while generating execution plan."
        )

        return {
            "success": False,
            "execution_plan": None,
            "message": "Unable to generate the PostgreSQL execution plan."
        }

    except Exception:
        logger.exception(
            "Unexpected error occurred while generating execution plan."
        )

        return {
            "success": False,
            "execution_plan": None,
            "message": "An unexpected error occurred while analyzing the query."
        }
