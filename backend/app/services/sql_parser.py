

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


def validate_sql(sql: str) -> dict:
    """
    Parse and validate a single PostgreSQL query.

    Initially, only read-only query statement types
    are supported. This function does not execute SQL.
    """

    if not sql or not sql.strip():
        return {
            "valid": False,
            "statement_type": None,
            "message": "SQL query cannot be empty."
        }

    try:
        statements = sqlglot.parse(sql, read="postgres")

    except ParseError:
        return {
            "valid": False,
            "statement_type": None,
            "message": "Invalid PostgreSQL SQL syntax."
        }

    # Only one SQL statement is supported at a time.
    if len(statements) != 1 or statements[0] is None:
        return {
            "valid": False,
            "statement_type": None,
            "message": "Only one SQL statement is allowed."
        }

    statement = statements[0]

    # Accept query expressions such as SELECT and UNION.
    if not isinstance(statement, exp.Query):

        statement_type = statement.key.upper()

        # Recognized SQL statements that QueryLens does not support.
        unsupported_statements = {
            "DROP",
            "CREATE",
            "ALTER",
            "TRUNCATE",
            "DELETE",
            "UPDATE",
            "INSERT",
            "MERGE",
        }

        if statement_type in unsupported_statements:
            return {
                "valid": False,
                "statement_type": statement_type,
                "message": "Only read-only query statements are supported."
            }

        # Reject malformed or unrecognized expressions.
        return {
            "valid": False,
            "statement_type": None,
            "message": "Invalid PostgreSQL SQL syntax or unsupported expression."
        }

    # Reject SELECT INTO, which creates a table.
    if isinstance(statement, exp.Select):
        if statement.args.get("into") is not None:
            return {
                "valid": False,
                "statement_type": "SELECT",
                "message": "SELECT INTO is not supported."
            }

        # Reject SELECT FOR UPDATE / FOR SHARE locking clauses.
        if statement.args.get("locks"):
            return {
                "valid": False,
                "statement_type": "SELECT",
                "message": "Locking clauses are not supported."
            }

    return {
        "valid": True,
        "statement_type": statement.key.upper(),
        "message": "SQL query parsed successfully."
    }
