import logging

import psycopg

from app.database import get_readonly_database_connection


logger = logging.getLogger(__name__)


def get_table_indexes(schema_name: str, table_name: str) -> dict:
    """
    Retrieve index metadata for a PostgreSQL table.

    Uses the restricted read-only database connection.
    Does not modify database objects.
    """

    query = """
        SELECT
            ns.nspname AS schema_name,
            tbl.relname AS table_name,
            idx.relname AS index_name,
            am.amname AS index_type,
            i.indisunique AS is_unique,
            i.indisprimary AS is_primary,

            ARRAY(
                SELECT a.attname
                FROM unnest(i.indkey)
                    WITH ORDINALITY AS k(attnum, ordinality)
                JOIN pg_attribute a
                    ON a.attrelid = tbl.oid
                    AND a.attnum = k.attnum
                WHERE k.ordinality <= i.indnkeyatts
                ORDER BY k.ordinality
            ) AS indexed_columns,

            ARRAY(
                SELECT a.attname
                FROM unnest(i.indkey)
                    WITH ORDINALITY AS k(attnum, ordinality)
                JOIN pg_attribute a
                    ON a.attrelid = tbl.oid
                    AND a.attnum = k.attnum
                WHERE k.ordinality > i.indnkeyatts
                ORDER BY k.ordinality
            ) AS included_columns,

            i.indpred IS NOT NULL AS is_partial,
            pg_get_indexdef(idx.oid) AS index_definition

        FROM pg_index i
        JOIN pg_class tbl
            ON tbl.oid = i.indrelid
        JOIN pg_class idx
            ON idx.oid = i.indexrelid
        JOIN pg_namespace ns
            ON ns.oid = tbl.relnamespace
        JOIN pg_am am
            ON am.oid = idx.relam

        WHERE (%s::text IS NULL OR ns.nspname = %s)
        AND tbl.relname = %s

        ORDER BY idx.relname;
    """

    try:
        with get_readonly_database_connection() as connection:
            connection.execute("SET TRANSACTION READ ONLY")

            with connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (schema_name, schema_name, table_name),
                )
                rows = cursor.fetchall()

        indexes = []

        for row in rows:
            indexes.append({
                "schema_name": row[0],
                "table_name": row[1],
                "index_name": row[2],
                "index_type": row[3],
                "is_unique": row[4],
                "is_primary": row[5],
                "indexed_columns": row[6],
                "included_columns": row[7],
                "is_partial": row[8],
                "index_definition": row[9],
            })

        return {
            "success": True,
            "total_indexes": len(indexes),
            "indexes": indexes,
            "message": "Table indexes retrieved successfully.",
        }

    except psycopg.Error:
        logger.exception("PostgreSQL error while retrieving table indexes.")

        return {
            "success": False,
            "total_indexes": 0,
            "indexes": [],
            "message": "Unable to retrieve table index information.",
        }

    except Exception:
        logger.exception("Unexpected error while retrieving table indexes.")

        return {
            "success": False,
            "total_indexes": 0,
            "indexes": [],
            "message": "An unexpected error occurred while inspecting indexes.",
        }
    
def find_indexes_for_column(
    indexes: list,
    column_name: str,
) -> list:
    """
    Find indexes that include a given column
    as one of their indexed key columns.
    """
    if not isinstance(indexes, list):
        return []

    if not isinstance(column_name, str) or not column_name.strip():
        return []

    matching_indexes = []

    for index in indexes:
        if not isinstance(index, dict):
            continue

        indexed_columns = index.get("indexed_columns", [])

        if column_name in indexed_columns:
            matching_indexes.append(index)

    return matching_indexes

def analyze_index_coverage(
    indexes: list,
    column_name: str,
    filter_type: str,
) -> dict:
    """
    Assess whether existing indexes may support
    a column filter.

    This is a metadata-based assessment, not a
    guarantee that PostgreSQL will use an index.
    """

    if not isinstance(indexes, list):
        return {
            "success": False,
            "has_matching_index": False,
            "matching_indexes": [],
            "message": "Invalid index metadata.",
        }

    if not isinstance(column_name, str) or not column_name.strip():
        return {
            "success": False,
            "has_matching_index": False,
            "matching_indexes": [],
            "message": "Invalid column name.",
        }

    supported_filter_types = {"equality", "range"}

    if filter_type not in supported_filter_types:
        return {
            "success": True,
            "has_matching_index": False,
            "matching_indexes": [],
            "message": (
                "Automatic index coverage assessment is not "
                "supported for this filter type."
            ),
        }

    matching_indexes = []

    for index in indexes:
        if not isinstance(index, dict):
            continue

        if index.get("index_type") != "btree":
            continue

        if index.get("is_partial"):
            continue

        indexed_columns = index.get("indexed_columns", [])

        if not indexed_columns:
            continue

        # B-tree indexes can generally support equality
        # and range filters on their leading key column.
        if indexed_columns[0] == column_name:
            matching_indexes.append(index)

    return {
        "success": True,
        "has_matching_index": bool(matching_indexes),
        "matching_indexes": matching_indexes,
        "message": (
            "A potentially suitable B-tree index was found."
            if matching_indexes
            else "No matching B-tree index was found."
        ),
    }

def get_table_schemas(table_name: str) -> dict:
    """
    Find all schemas containing a table with the given name.

    This lookup is independent of indexes, so tables without
    indexes are also discovered.
    """

    query = """
        SELECT
            ns.nspname AS schema_name,
            tbl.relname AS table_name
        FROM pg_class tbl
        JOIN pg_namespace ns
            ON ns.oid = tbl.relnamespace
        WHERE tbl.relname = %s
        AND tbl.relkind IN ('r', 'p')
        ORDER BY ns.nspname;
    """

    try:
        with get_readonly_database_connection() as connection:
            connection.execute("SET TRANSACTION READ ONLY")

            with connection.cursor() as cursor:
                cursor.execute(query, (table_name,))
                rows = cursor.fetchall()

        schemas = [
            {
                "schema_name": row[0],
                "table_name": row[1],
            }
            for row in rows
        ]

        return {
            "success": True,
            "total_matches": len(schemas),
            "tables": schemas,
            "message": "Table schema lookup completed successfully.",
        }

    except psycopg.Error:
        logger.exception("PostgreSQL error while discovering table schemas.")

        return {
            "success": False,
            "total_matches": 0,
            "tables": [],
            "message": "Unable to discover table schemas.",
        }

    except Exception:
        logger.exception("Unexpected error while discovering table schemas.")

        return {
            "success": False,
            "total_matches": 0,
            "tables": [],
            "message": "An unexpected error occurred while discovering table schemas.",
        }