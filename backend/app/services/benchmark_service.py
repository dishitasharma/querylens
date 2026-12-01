
import logging
import statistics

import psycopg
import sqlglot
from sqlglot import exp

from app.database import get_readonly_database_connection


logger = logging.getLogger(__name__)


# Benchmark configuration
BENCHMARK_TIMEOUT_MS = 5000
DEFAULT_REPETITIONS = 3
MIN_REPETITIONS = 1
MAX_REPETITIONS = 3

# Tables approved for benchmark execution.
ALLOWED_BENCHMARK_TABLES = {
    "public.querylens_demo_customers",
}

# SQLGlot function classes explicitly approved for benchmarking.
ALLOWED_FUNCTION_TYPES = {
    exp.Count,
    exp.Upper,
    exp.Lower,
    exp.Sum,
    exp.Avg,
    exp.Min,
    exp.Max,
    exp.Coalesce,
    exp.CurrentTimestamp,
}

def validate_repetitions(repetitions: int) -> dict:
    """
    Validate the number of times a query should be benchmarked.
    """

    if not isinstance(repetitions, int) or isinstance(repetitions, bool):
        return {
            "valid": False,
            "message": "Repetitions must be an integer."
        }

    if repetitions < MIN_REPETITIONS or repetitions > MAX_REPETITIONS:
        return {
            "valid": False,
            "message": (
                f"Repetitions must be between "
                f"{MIN_REPETITIONS} and {MAX_REPETITIONS}."
            )
        }

    return {
        "valid": True,
        "repetitions": repetitions,
        "message": "Repetition count is valid."
    }


def validate_benchmark_tables(sql: str) -> dict:
    """
    Ensure that a benchmark query references only approved tables.
    """

    try:
        statements = sqlglot.parse(sql, read="postgres")

        if len(statements) != 1 or statements[0] is None:
            return {
                "valid": False,
                "message": "Only one SQL statement is allowed."
            }

        statement = statements[0]
        if not isinstance(statement, exp.Select):
            return {
                "valid": False,
                "message": "Only SELECT statements are supported for benchmarking."
            }

        if statement.find(exp.With):
            return {
                "valid": False,
                "message": "CTEs are not supported for benchmarking."
            }

        if statement.find(exp.Subquery):
            return {
                "valid": False,
                "message": "Subqueries are not supported for benchmarking."
            }

        if statement.find(exp.Join):
            return {
                "valid": False,
                "message": "JOIN operations are not supported for benchmarking yet."
            }

        if not isinstance(statement, exp.Query):
            return {
                "valid": False,
                "message": "Only read-only queries are supported."
            }

        referenced_tables = set()

        for table in statement.find_all(exp.Table):
            if not table.db:
                return {
                    "valid": False,
                    "message": "Table references must explicitly specify the public schema."
                }

            table_name = table.name.lower()
            schema_name = table.db.lower()

            referenced_tables.add(f"{schema_name}.{table_name}")

        if not referenced_tables:
            return {
                "valid": False,
                "message": "The query must reference an approved table."
            }

        disallowed_tables = (
            referenced_tables - ALLOWED_BENCHMARK_TABLES
        )

        if disallowed_tables:
            return {
                "valid": False,
                "message": "The query references tables that are not approved for benchmarking.",
                "disallowed_tables": sorted(disallowed_tables)
            }

        return {
            "valid": True,
            "referenced_tables": sorted(referenced_tables),
            "message": "All referenced tables are approved."
        }

    except Exception:
        logger.exception("Failed to validate benchmark query tables.")

        return {
            "valid": False,
            "message": "Unable to validate the benchmark query."
        }

def validate_benchmark_functions(sql: str) -> dict:
    """
    Allow only explicitly approved SQL functions.
    Reject unknown and anonymous function calls.
    """

    try:
        statement = sqlglot.parse_one(sql, read="postgres")

        for function in statement.find_all(exp.Func):
            if type(function) not in ALLOWED_FUNCTION_TYPES:
                return {
                    "valid": False,
                    "message": (
                        f"Function '{function.sql()}' "
                        "is not approved for benchmarking."
                    )
                }

        return {
            "valid": True,
            "message": "All SQL functions are approved."
        }

    except Exception:
        logger.exception("Failed to validate benchmark SQL functions.")

        return {
            "valid": False,
            "message": "Unable to validate SQL functions."
        }

def validate_benchmark_request(
    sql: str,
    repetitions: int = DEFAULT_REPETITIONS
) -> dict:
    """
    Validate all requirements before benchmarking a query.
    """

    repetition_result = validate_repetitions(repetitions)

    if not repetition_result["valid"]:
        return repetition_result

    table_result = validate_benchmark_tables(sql)

    if not table_result["valid"]:
        return table_result

    function_result = validate_benchmark_functions(sql)

    if not function_result["valid"]:
        return function_result

    return {
        "valid": True,
        "repetitions": repetitions,
        "referenced_tables": table_result["referenced_tables"],
        "message": "Benchmark request validation successful."
    }