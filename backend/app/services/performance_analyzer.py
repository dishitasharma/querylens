
def analyze_performance(execution_plan: list) -> dict:
    """
    Identify potential performance issues from a PostgreSQL
    JSON execution plan.
    """

    if not isinstance(execution_plan, list) or not execution_plan:
        return {
            "success": False,
            "findings": [],
            "message": "Invalid or empty execution plan.",
        }

    findings = []

    def traverse_plan(node):
        if not isinstance(node, dict):
            return

        node_type = node.get("Node Type")

        # Initial sequential scan detection.
        if node_type == "Seq Scan":
            relation_name = node.get("Relation Name", "unknown table")
            estimated_cost = node.get("Total Cost", 0)
            estimated_rows = node.get("Plan Rows", 0)

            filter_condition = node.get("Filter")
            rows_removed = node.get("Rows Removed by Filter")

            findings.append({
                "type": "sequential_scan",
                "severity": "info",
                "title": f"Sequential scan on {relation_name}",
                "description": (
                    f"PostgreSQL is scanning the {relation_name} table "
                    "sequentially instead of using an index."
                ),
                "estimated_cost": estimated_cost,
                "estimated_rows": estimated_rows,
                "filter_condition": filter_condition,
                "rows_removed_by_filter": rows_removed,
                "recommendation": (
                    "Review the query filters and table size. "
                    "Consider an index only if the scan is expensive "
                    "and an appropriate index would help."
                ),
            })


        # Initial sort operation detection.
        if node_type in {"Sort", "Incremental Sort"}:
            sort_method = node.get("Sort Method")
            sort_keys = node.get("Sort Key", [])
            sort_space_used = node.get("Sort Space Used")
            sort_space_type = node.get("Sort Space Type")

            findings.append({
                "type": "sort_operation",
                "severity": "info",
                "title": f"{node_type} operation detected",
                "description": (
                    "PostgreSQL is performing a sort operation. "
                    "Its resource usage should be reviewed for large datasets."
                ),
                "sort_method": sort_method,
                "sort_keys": sort_keys,
                "sort_space_used": sort_space_used,
                "sort_space_type": sort_space_type,
                "recommendation": (
                    "Review the sort keys and query filters. "
                    "Check whether an appropriate index could reduce "
                    "the sorting work."
                ),
            })


        # Initial join operation detection.
        join_types = {
            "Nested Loop",
            "Hash Join",
            "Merge Join",
        }

        if node_type in join_types:
            findings.append({
                "type": "join_operation",
                "severity": "info",
                "title": f"{node_type} detected",
                "description": (
                    f"PostgreSQL is using a {node_type} "
                    "to combine rows from multiple inputs."
                ),
                "estimated_cost": node.get("Total Cost"),
                "estimated_rows": node.get("Plan Rows"),
                "join_condition": node.get("Join Filter"),
                "recommendation": (
                    "Review the join condition, input sizes, "
                    "and available indexes. The chosen join strategy "
                    "may be appropriate for the query."
                ),
            })


        # Visit child plan nodes.
        for child in node.get("Plans", []):
            traverse_plan(child)

    for plan_item in execution_plan:
        if not isinstance(plan_item, dict):
            continue

        root_plan = plan_item.get("Plan")

        if isinstance(root_plan, dict):
            traverse_plan(root_plan)

    return {
        "success": True,
        "total_findings": len(findings),
        "findings": findings,
        "message": "Performance analysis completed successfully.",
    }
