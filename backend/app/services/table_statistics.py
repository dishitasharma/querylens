
import logging

import psycopg

from app.database import get_readonly_database_connection


logger = logging.getLogger(__name__)


def get_table_statistics(schema_name: str, table_name: str) -> dict:
    """
    Retrieve PostgreSQL statistics for a table.

    Includes row estimates, table scans, tuple activity,
    storage size, and maintenance timestamps.

    Uses the restricted read-only database connection.
    Does not modify database objects.
    """

    query = """
        SELECT
            stats.schemaname,
            stats.relname,
            stats.n_live_tup,
            stats.n_dead_tup,
            stats.seq_scan,
            stats.seq_tup_read,
            stats.idx_scan,
            stats.idx_tup_fetch,
            stats.last_vacuum,
            stats.last_autovacuum,
            stats.last_analyze,
            stats.last_autoanalyze,
            pg_total_relation_size(stats.relid) AS total_size_bytes
        FROM pg_stat_user_tables AS stats
        WHERE stats.schemaname = %s
        AND stats.relname = %s;
    """

    try:
        with get_readonly_database_connection() as connection:
            connection.execute("SET TRANSACTION READ ONLY")

            with connection.cursor() as cursor:
                cursor.execute(query, (schema_name, table_name))
                row = cursor.fetchone()

        if row is None:
            return {
                "success": False,
                "statistics": None,
                "message": "Table statistics were not found.",
            }

        statistics = {
            "schema_name": row[0],
            "table_name": row[1],
            "live_rows": row[2],
            "dead_rows": row[3],
            "sequential_scans": row[4],
            "sequential_tuples_read": row[5],
            "index_scans": row[6],
            "index_tuples_fetched": row[7],
            "last_vacuum": row[8],
            "last_autovacuum": row[9],
            "last_analyze": row[10],
            "last_autoanalyze": row[11],
            "total_size_bytes": row[12],
        }

        return {
            "success": True,
            "statistics": statistics,
            "message": "Table statistics retrieved successfully.",
        }

    except psycopg.Error:
        logger.exception(
            "PostgreSQL error while retrieving table statistics."
        )

        return {
            "success": False,
            "statistics": None,
            "message": "Unable to retrieve table statistics.",
        }

    except Exception:
        logger.exception(
            "Unexpected error while retrieving table statistics."
        )

        return {
            "success": False,
            "statistics": None,
            "message": "An unexpected error occurred while retrieving table statistics.",
        }
