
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

ALLOWED_BENCHMARK_CAST_TYPES = {
    exp.DType.TEXT,
    exp.DType.VARCHAR,
    exp.DType.CHAR,
    exp.DType.BPCHAR,
    exp.DType.INT,
    exp.DType.BIGINT,
    exp.DType.SMALLINT,
    exp.DType.DECIMAL,
    exp.DType.FLOAT,
    exp.DType.DOUBLE,
    exp.DType.BOOLEAN,
    exp.DType.DATE,
    exp.DType.TIMESTAMP,
    exp.DType.TIMESTAMPTZ,
}

# SQLGlot expression types explicitly approved for benchmarking.
# Any AST node not listed here is rejected.
ALLOWED_BENCHMARK_AST_TYPES = {
    # Query structure
    exp.Select,
    exp.From,
    exp.Table,
    exp.Identifier,
    exp.Column,
    exp.Star,

    # Functions and expressions
    exp.Count,
    exp.Upper,
    exp.Lower,
    exp.Sum,
    exp.Avg,
    exp.Min,
    exp.Max,
    exp.Coalesce,
    exp.CurrentTimestamp,
    exp.Cast,
    exp.DataType,

    # Literals and arithmetic
    exp.Literal,
    exp.Add,

    # Filtering
    exp.Where,
    exp.EQ,
    exp.GT,
    exp.ILike,
    exp.Between,
    exp.In,

    # Conditional expressions
    exp.Case,
    exp.If,

    # Result handling
    exp.Distinct,
    exp.Order,
    exp.Ordered,
    exp.Limit,
    exp.Offset,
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

        if statement.find(exp.Into):
            return {
                "valid": False,
                "message": "SELECT INTO is not supported for benchmarking."
            }

        if statement.find(exp.Lock):
            return {
                "valid": False,
                "message": "Row-locking queries are not supported for benchmarking."
            }

        if statement.find(exp.TableSample):
            return {
                "valid": False,
                "message": "TABLESAMPLE is not supported for benchmarking."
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
            # CAST is a SQL expression, not an executable
            # PostgreSQL function call. Permit it separately.
            if isinstance(function, exp.Cast):
                continue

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

def validate_benchmark_ast(sql: str) -> dict:
    """
    Reject SQL queries containing unsupported AST expression types.
    """

    try:
        statement = sqlglot.parse_one(sql, read="postgres")

        unsupported_nodes = set()

        for node in statement.walk():
            if type(node) not in ALLOWED_BENCHMARK_AST_TYPES:
                unsupported_nodes.add(type(node).__name__)

            if isinstance(node, exp.Cast):
                target_type = node.args.get("to")

                if (
                    not isinstance(target_type, exp.DataType)
                    or target_type.this not in ALLOWED_BENCHMARK_CAST_TYPES
                ):
                    unsupported_nodes.add("UnsupportedCastType")

        unsupported_nodes = sorted(unsupported_nodes)

        if unsupported_nodes:
            return {
                "valid": False,
                "message": (
                    "The query contains unsupported SQL constructs: "
                    + ", ".join(unsupported_nodes)
                ),
                "unsupported_nodes": unsupported_nodes,
            }

        return {
            "valid": True,
            "message": "All SQL expression types are approved."
        }

    except Exception:
        logger.exception("Failed to validate benchmark SQL structure.")

        return {
            "valid": False,
            "message": "Unable to validate SQL query structure."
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

    # Check functions first to provide specific rejection messages.
    function_result = validate_benchmark_functions(sql)

    if not function_result["valid"]:
        return function_result

    # Then validate every expression in the SQL AST.
    ast_result = validate_benchmark_ast(sql)

    if not ast_result["valid"]:
        return ast_result

    return {
        "valid": True,
        "repetitions": repetitions,
        "referenced_tables": table_result["referenced_tables"],
        "message": "Benchmark request validation successful."
    }

def run_single_benchmark(sql: str) -> dict:
    """
    Validate and execute one benchmark run.
    This public function is safe to call independently.
    """

    validation_result = validate_benchmark_request(sql)

    if not validation_result["valid"]:
        return {
            "success": False,
            "message": validation_result["message"]
        }

    return _run_single_benchmark_validated(sql)


def _run_single_benchmark_validated(sql: str) -> dict:
    """
    Execute one benchmark run after request validation.
    Only call this helper after validating the benchmark request.
    """

    explain_query = (
        f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"
    )

    try:
        with get_readonly_database_connection() as connection:
            connection.execute("SET TRANSACTION READ ONLY")

            with connection.cursor() as cursor:
                cursor.execute(
                    f"SET LOCAL statement_timeout = '{BENCHMARK_TIMEOUT_MS}ms'"
                )

                cursor.execute(explain_query)

                result = cursor.fetchone()

                if result is None:
                    return {
                        "success": False,
                        "message": "PostgreSQL did not return an execution plan."
                    }

                execution_plan = result[0]

                if isinstance(execution_plan, str):
                    import json
                    execution_plan = json.loads(execution_plan)

                plan_data = execution_plan[0]

                execution_time = plan_data.get("Execution Time")
                planning_time = plan_data.get("Planning Time")
                root_plan = plan_data.get("Plan", {})

                buffer_metrics = {
                    "shared_hit_blocks": root_plan.get("Shared Hit Blocks", 0),
                    "shared_read_blocks": root_plan.get("Shared Read Blocks", 0),
                    "shared_dirtied_blocks": root_plan.get("Shared Dirtied Blocks", 0),
                    "shared_written_blocks": root_plan.get("Shared Written Blocks", 0),
                }

                if execution_time is None:
                    return {
                        "success": False,
                        "message": "Execution time was not returned by PostgreSQL."
                    }

                return {
                    "success": True,
                    "execution_plan": execution_plan,
                    "execution_time_ms": execution_time,
                    "planning_time_ms": planning_time,
                    "buffer_metrics": buffer_metrics,
                    "message": "Benchmark run completed successfully."
                }

    except psycopg.Error:
        logger.exception("Database error during benchmark execution.")

        return {
            "success": False,
            "message": "Unable to execute the benchmark query."
        }

    except Exception:
        logger.exception("Unexpected error during benchmark execution.")

        return {
            "success": False,
            "message": "An unexpected error occurred during benchmarking."
        }



def run_benchmark(
    sql: str,
    repetitions: int = DEFAULT_REPETITIONS
) -> dict:
    """
    Execute a query multiple times and calculate execution-time statistics.
    """

    validation_result = validate_benchmark_request(sql, repetitions)

    if not validation_result["valid"]:
        return {
            "success": False,
            "message": validation_result["message"]
        }

    execution_times = []
    planning_times = []
    execution_plans = []

    total_buffer_metrics = {
        "shared_hit_blocks": 0,
        "shared_read_blocks": 0,
        "shared_dirtied_blocks": 0,
        "shared_written_blocks": 0,
    }

    for _ in range(repetitions):
        result = _run_single_benchmark_validated(sql)

        if not result["success"]:
            return {
                "success": False,
                "message": result["message"]
            }

        execution_times.append(result["execution_time_ms"])
        execution_plans.append(result["execution_plan"])

        if result["planning_time_ms"] is not None:
            planning_times.append(result["planning_time_ms"])

        for metric, value in result["buffer_metrics"].items():
            total_buffer_metrics[metric] += value

    return {
        "success": True,
        "repetitions": repetitions,
        "execution_times_ms": execution_times,
        "minimum_execution_time_ms": min(execution_times),
        "maximum_execution_time_ms": max(execution_times),
        "median_execution_time_ms": statistics.median(execution_times),
        "planning_times_ms": planning_times,
        "total_buffer_metrics": total_buffer_metrics,
        "execution_plans": execution_plans,
        "message": "Benchmark completed successfully."
    }
