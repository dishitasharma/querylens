import re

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

                recommendations.append({
                    "category": "indexing",
                    "priority": "medium",
                    "title": title,
                    "description": description,
                    "reason": (
                        f"Filter type: {filter_type}. "
                        f"Filter condition: {filter_condition}. "
                        f"Estimated rows: {estimated_rows}."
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
