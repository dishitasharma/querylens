import re
from app.services.index_advisor import (
    analyze_index_coverage,
    get_table_indexes,
    get_table_schemas,
)
from app.services.table_statistics import get_table_statistics

def classify_filter_condition(filter_condition: str) -> str:
    """
    Classify a PostgreSQL EXPLAIN filter condition.

    This is a lightweight heuristic, not a complete SQL parser.
    """
    if not isinstance(filter_condition, str) or not filter_condition.strip():
        return "unknown"

    # Detect LIKE/ILIKE patterns that begin with % or _.
    like_match = re.search(
        r"(?:~~\*?|LIKE|ILIKE)\s*'((?:''|[^'])*)'",
        filter_condition,
        re.IGNORECASE,
    )

    if like_match:
        pattern = like_match.group(1)

        if pattern.startswith(("%", "_")):
            return "leading_wildcard_like"

        return "like_pattern"

    # Detect equality comparisons.
    if re.search(r"(?<![<>=!])=(?!=)", filter_condition):
        return "equality"

    # Detect range comparisons.
    if re.search(r">=|<=|(?<![<>=!])>|(?<![<>=!])<", filter_condition):
        return "range"

    return "other"

def extract_filter_column(filter_condition: str) -> str | None:
    """
    Extract a column name from a simple PostgreSQL
    equality or range filter condition.

    Complex expressions are intentionally not guessed.
    """

    if not isinstance(filter_condition, str):
        return None

    pattern = (
        r'^\s*\(*\s*'
        r'(?:(?:"?[\w]+"?)\s*\.\s*)?'
        r'(?P<column>"(?:[^"]|"")*"|[A-Za-z_][A-Za-z0-9_$]*)'
        r'\s*(?:>=|<=|=|>|<)\s*'
    )

    match = re.search(pattern, filter_condition)

    if not match:
        return None

    column_name = match.group("column")

    # Remove surrounding quotes from PostgreSQL quoted identifiers.
    if column_name.startswith('"') and column_name.endswith('"'):
        column_name = column_name[1:-1].replace('""', '"')

    return column_name

def assess_finding_index_coverage(finding: dict) -> dict:
    """
    Check whether an existing B-tree index may cover
    a simple equality or range filter.
    """

    filter_condition = finding.get("filter_condition")

    if not filter_condition:
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": "No filter condition available.",
        }

    filter_type = classify_filter_condition(filter_condition)

    if filter_type not in {"equality", "range"}:
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": "Index coverage assessment is not supported for this filter type yet.",
        }

    schema_name = finding.get("schema_name")
    table_name = finding.get("relation_name")

    if not table_name:
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": "Table information is unavailable.",
        }

    column_name = extract_filter_column(filter_condition)

    if not column_name:
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": "Could not reliably extract the filter column.",
        }

    if not schema_name:
        schema_result = get_table_schemas(table_name)

        if not schema_result.get("success"):
            return {
                "status": "not_assessed",
                "matching_indexes": [],
                "message": "Unable to discover the table schema.",
            }

        discovered_tables = schema_result.get("tables", [])

        if len(discovered_tables) == 0:
            return {
                "status": "not_assessed",
                "matching_indexes": [],
                "message": "No matching table was found in the database.",
            }

        if len(discovered_tables) > 1:
            return {
                "status": "not_assessed",
                "matching_indexes": [],
                "message": "Multiple schemas contain this table name; schema resolution is ambiguous.",
            }

        schema_name = discovered_tables[0]["schema_name"]

    index_result = get_table_indexes(schema_name, table_name)
    
    if not index_result.get("success"):
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": "Unable to retrieve existing index metadata.",
        }

    coverage_result = analyze_index_coverage(
        index_result.get("indexes", []),
        column_name,
        filter_type,
    )

    if not coverage_result.get("success"):
        return {
            "status": "not_assessed",
            "matching_indexes": [],
            "message": coverage_result.get("message"),
        }

    return {
        "status": (
            "covered"
            if coverage_result.get("has_matching_index")
            else "not_covered"
        ),
        "column_name": column_name,
        "matching_indexes": coverage_result.get("matching_indexes", []),
        "message": coverage_result.get("message"),
    }

def assess_finding_table_statistics(finding: dict) -> dict:
    """
    Retrieve table-level PostgreSQL statistics for a finding.

    Statistics provide supporting context for recommendations.
    They do not independently determine index usefulness.
    """

    table_name = finding.get("relation_name")
    schema_name = finding.get("schema_name")

    if not table_name:
        return {
            "status": "not_assessed",
            "statistics": None,
            "message": "Table information is unavailable.",
        }

    if not schema_name:
        schema_result = get_table_schemas(table_name)

        if not schema_result.get("success"):
            return {
                "status": "not_assessed",
                "statistics": None,
                "message": "Unable to discover the table schema.",
            }

        discovered_tables = schema_result.get("tables", [])

        if len(discovered_tables) == 0:
            return {
                "status": "not_assessed",
                "statistics": None,
                "message": "No matching table was found in the database.",
            }

        if len(discovered_tables) > 1:
            return {
                "status": "not_assessed",
                "statistics": None,
                "message": "Multiple schemas contain this table name.",
            }

        schema_name = discovered_tables[0]["schema_name"]

    result = get_table_statistics(schema_name, table_name)

    if not result.get("success"):
        return {
            "status": "not_assessed",
            "statistics": None,
            "message": result.get(
                "message",
                "Unable to retrieve table statistics.",
            ),
        }

    return {
        "status": "available",
        "statistics": result.get("statistics"),
        "message": result.get("message"),
    }

def calculate_filter_selectivity(
    estimated_rows: int | float | None,
    live_rows: int | None,
) -> dict:
    """
    Estimate the percentage of table rows returned by a filter.

    This is a planner-estimate-based heuristic, not an
    exact measurement of query selectivity.
    """

    if (
        isinstance(estimated_rows, bool)
        or not isinstance(estimated_rows, (int, float))
        or estimated_rows < 0
    ):
        return {
            "status": "not_assessed",
            "selectivity_percentage": None,
            "message": "Invalid estimated row count.",
        }

    if (
        isinstance(live_rows, bool)
        or not isinstance(live_rows, int)
        or live_rows <= 0
    ):
        return {
            "status": "not_assessed",
            "selectivity_percentage": None,
            "message": "Valid table row statistics are unavailable.",
        }

    selectivity = min(
        (estimated_rows / live_rows) * 100,
        100.0,
    )

    return {
        "status": "available",
        "selectivity_percentage": round(selectivity, 2),
        "message": "Estimated filter selectivity calculated successfully.",
    }

def generate_recommendations(findings: list) -> dict:
    """
    Generate structured optimization recommendations
    from performance analyzer findings.

    This service does not execute SQL or modify database objects.
    """

    if not isinstance(findings, list):
        return {
            "success": False,
            "total_recommendations": 0,
            "recommendations": [],
            "message": "Invalid performance findings.",
        }

    recommendations = []

    for finding in findings:
        if not isinstance(finding, dict):
            continue

        finding_type = finding.get("type")

        if finding_type == "sequential_scan":
            filter_condition = finding.get("filter_condition")
            estimated_rows = finding.get("estimated_rows")
            index_coverage = {
                "status": "not_assessed",
                "matching_indexes": [],
                "message": "Index coverage has not been assessed.",
            }
            table_statistics = {
                "status": "not_assessed",
                "statistics": None,
                "message": "Table statistics have not been assessed.",
            }

            if finding.get("relation_name"):
                table_statistics = assess_finding_table_statistics(finding)

            table_stats = table_statistics.get("statistics")

            filter_selectivity = {
                "status": "not_assessed",
                "selectivity_percentage": None,
                "message": "Filter selectivity could not be assessed.",
            }

            if table_statistics.get("status") == "available" and table_stats:
                filter_selectivity = calculate_filter_selectivity(
                    estimated_rows,
                    table_stats.get("live_rows"),
                )
            priority = "medium"
            if filter_condition:
                filter_type = classify_filter_condition(filter_condition)

                if filter_type == "leading_wildcard_like":
                    title = "Investigate pattern-matching indexes"
                    description = (
                        "The query uses a LIKE pattern that starts with "
                        "a wildcard. A conventional B-tree index generally "
                        "cannot efficiently support this pattern."
                    )
                    suggested_action = (
                        "If this search pattern is important to the workload, "
                        "investigate PostgreSQL's pg_trgm extension with a "
                        "GIN or GiST index. Check extension availability "
                        "and benchmark before making changes."
                    )
                    trade_offs = (
                        "Trigram indexes consume storage and add write "
                        "overhead. They may not be worthwhile for small "
                        "tables or infrequent searches."
                    )
                    confidence = "medium"

                elif filter_type in {"equality", "range"}:
                    title = "Review B-tree indexing opportunities"
                    description = (
                        f"The query uses a sequential scan with a "
                        f"{filter_type} filter. A suitable index may "
                        "reduce the amount of data PostgreSQL examines."
                    )
                    suggested_action = (
                        "Review the filtered columns, table size, "
                        "selectivity, and existing indexes. Consider "
                        "whether a suitable B-tree index would help."
                    )
                    trade_offs = (
                        "Additional indexes consume storage and can "
                        "increase the cost of INSERT, UPDATE, and DELETE "
                        "operations. The planner may still prefer a "
                        "sequential scan."
                    )
                    confidence = "medium"

                elif filter_type == "like_pattern":
                    title = "Review LIKE pattern indexing"
                    description = (
                        "The query uses a LIKE pattern without a leading "
                        "wildcard. Depending on the pattern, collation, "
                        "and operator class, an index may help."
                    )
                    suggested_action = (
                        "Review the pattern, column type, collation, "
                        "and existing indexes. Check whether a suitable "
                        "B-tree operator class can support the search."
                    )
                    trade_offs = (
                        "Index usefulness depends on the search pattern "
                        "and database configuration. Additional indexes "
                        "also increase storage and write overhead."
                    )
                    confidence = "medium"

                else:
                    title = "Review indexing opportunities"
                    description = (
                        "The query uses a sequential scan with a filter. "
                        "Review whether an appropriate index could "
                        "reduce the amount of data PostgreSQL examines."
                    )
                    suggested_action = (
                        "Inspect the filter columns, table size, "
                        "selectivity, and existing indexes before "
                        "considering a new index."
                    )
                    trade_offs = (
                        "Additional indexes consume storage and can "
                        "increase the cost of INSERT, UPDATE, and DELETE "
                        "operations."
                    )
                    confidence = "low"
                if filter_condition and filter_type in {"equality", "range"}:
                    index_coverage = assess_finding_index_coverage(finding)

                    if index_coverage["status"] == "covered":
                        matching_index_names = [
                            index.get("index_name")
                            for index in index_coverage["matching_indexes"]
                            if index.get("index_name")
                        ]

                        title = "Existing index may cover this filter"
                        description = (
                            "A potentially suitable B-tree index already exists "
                            "for the filtered column. PostgreSQL chose a sequential "
                            "scan despite that index being available."
                        )
                        if filter_selectivity["status"] == "available":
                            selectivity = filter_selectivity[
                                "selectivity_percentage"
                            ]

                            if selectivity >= 50:
                                suggested_action = (
                                    f"The filter is estimated to return "
                                    f"{selectivity}% of the table rows. "
                                    "A sequential scan may be more efficient "
                                    "than using the existing index. Retain "
                                    "the current index and validate the "
                                    "planner's choice using workload "
                                    "measurements before making changes."
                                )
                            else:
                                suggested_action = (
                                    f"The filter is estimated to return "
                                    f"{selectivity}% of the table rows. "
                                    "Although an existing index covers "
                                    "this filter, PostgreSQL chose a "
                                    "sequential scan. Investigate table "
                                    "size, data distribution, planner "
                                    "estimates, and execution costs before "
                                    "considering index changes."
                                )
                        else:
                            suggested_action = (
                                "An existing index may cover this filter. "
                                "Review table size, filter selectivity, "
                                "estimated row count, and execution plan. "
                                "Validate the planner's choice before "
                                "considering index changes."
                            )
                        trade_offs = (
                            "An existing index does not guarantee that an index scan "
                            "will be faster. The planner may correctly prefer a "
                            "sequential scan, particularly when many rows are needed."
                        )
                        confidence = "medium"
                        priority = "low"

                    elif index_coverage["status"] == "not_covered":
                        suggested_action = (
                            "No suitable non-partial B-tree index was found with "
                            "the filtered column as its leading key. Review table "
                            "size, selectivity, and workload before considering "
                            "a new index."
                        )
                recommendations.append({
                    "category": "indexing",
                    "priority": priority,
                    "table_statistics": table_statistics,
                    "filter_selectivity": filter_selectivity,
                    "index_coverage": {
                        "status": index_coverage["status"],
                        "column_name": index_coverage.get("column_name"),
                        "matching_indexes": [
                            index.get("index_name")
                            for index in index_coverage["matching_indexes"]
                            if index.get("index_name")
                        ],
                        "message": index_coverage["message"],
                    },
                    "title": title,
                    "description": description,
                    "reason": (
                        f"Filter type: {filter_type}. "
                        f"Filter condition: {filter_condition}. "
                        f"Estimated rows: {estimated_rows}. "
                        + (
                            f"Estimated filter selectivity: "
                            f"{filter_selectivity['selectivity_percentage']}% "
                            f"of approximately {table_stats['live_rows']} live rows."
                            if filter_selectivity["status"] == "available"
                            else "Filter selectivity could not be assessed."
                        )
                    ),
                    "suggested_action": suggested_action,
                    "trade_offs": trade_offs,
                    "confidence": confidence,
                })

        # Disk-based sort recommendations.
        elif finding_type == "sort_operation":
            if finding.get("severity") == "warning":
                recommendations.append({
                    "category": "sorting",
                    "priority": "high",
                    "title": "Investigate disk-based sorting",
                    "description": (
                        "PostgreSQL is using disk-based temporary "
                        "storage for a sort operation."
                    ),
                    "reason": (
                        f"Sort method: {finding.get('sort_method')}. "
                        f"Sort space type: "
                        f"{finding.get('sort_space_type')}."
                    ),
                    "suggested_action": (
                        "Review the sort keys, query filters, existing "
                        "indexes, and memory configuration. Investigate "
                        "whether the sorting work can be reduced."
                    ),
                    "trade_offs": (
                        "Indexing and memory configuration changes "
                        "can increase storage or resource consumption. "
                        "Validate changes against the workload."
                    ),
                    "confidence": "medium",
                })

        # Join recommendations.
        elif finding_type == "join_operation":
            join_title = finding.get("title", "Join operation")

            if join_title.startswith("Nested Loop"):
                recommendations.append({
                    "category": "joins",
                    "priority": "medium",
                    "title": "Review nested loop join inputs",
                    "description": (
                        "A nested loop join processes the inner input "
                        "for rows from the outer input."
                    ),
                    "reason": (
                        "Nested loop joins can become expensive when "
                        "the outer input is large and the inner input "
                        "requires repeated scans."
                    ),
                    "suggested_action": (
                        "Review both input sizes, estimated row counts, "
                        "and available indexes on the inner input."
                    ),
                    "trade_offs": (
                        "Adding an index consumes storage and may "
                        "increase write overhead. A nested loop can "
                        "already be the most efficient strategy."
                    ),
                    "confidence": "medium",
                })

            elif join_title.startswith("Hash Join"):
                hash_batches = finding.get("hash_batches")

                recommendations.append({
                    "category": "joins",
                    "priority": (
                        "high" if isinstance(hash_batches, int)
                        and not isinstance(hash_batches, bool)
                        and hash_batches > 1 else "medium"
                    ),
                    "title": "Review hash join memory usage",
                    "description": (
                        "A hash join builds a hash table to combine "
                        "rows from its input relations."
                    ),
                    "reason": (
                        f"Hash batches reported: {hash_batches}."
                    ),
                    "suggested_action": (
                        "Review input sizes, hash batches, and "
                        "available memory. Investigate whether the "
                        "hash operation uses multiple batches."
                    ),
                    "trade_offs": (
                        "Increasing memory allocation can affect "
                        "concurrent database workloads."
                    ),
                    "confidence": "medium",
                })

            elif join_title.startswith("Merge Join"):
                recommendations.append({
                    "category": "joins",
                    "priority": "low",
                    "title": "Review merge join input ordering",
                    "description": (
                        "A merge join combines inputs ordered by "
                        "their join keys."
                    ),
                    "reason": (
                        f"Sort keys reported: {finding.get('sort_keys')}."
                    ),
                    "suggested_action": (
                        "Review the join keys, input ordering, and "
                        "whether existing indexes can help avoid "
                        "additional sorting."
                    ),
                    "trade_offs": (
                        "Additional indexes consume storage and "
                        "increase write maintenance."
                    ),
                    "confidence": "low",
                })

    return {
        "success": True,
        "total_recommendations": len(recommendations),
        "recommendations": recommendations,
        "message": "Optimization recommendations generated successfully.",
    }
