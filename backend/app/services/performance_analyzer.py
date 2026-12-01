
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

        # Sequential scan detection.
        if node_type == "Seq Scan":
            relation_name = node.get("Relation Name")
            schema_name = node.get("Schema")
            display_name = relation_name or "unknown table"
            estimated_cost = node.get("Total Cost")
            estimated_rows = node.get("Plan Rows")

            filter_condition = node.get("Filter")
            rows_removed = node.get("Rows Removed by Filter")

            findings.append({
                "type": "sequential_scan",
                "severity": "info",
                "title": f"Sequential scan on {display_name}",
                "description": (
                    f"PostgreSQL is reading rows from {display_name} "
                    "using a sequential scan. This can be efficient for "
                    "small tables or queries that need many rows, but "
                    "may deserve investigation when a selective filter "
                    "is applied."
                ),
                "schema_name": schema_name,
                "relation_name": relation_name,
                "estimated_cost": estimated_cost,
                "estimated_rows": estimated_rows,
                "filter_condition": filter_condition,
                "rows_removed_by_filter": rows_removed,
                "recommendation": (
                    "Review the table size, filter selectivity, and "
                    "query execution plan. Consider whether an index "
                    "could help, but do not assume that replacing the "
                    "sequential scan will improve performance."
                ),
            })
        # Sort operation detection.
        if node_type in {"Sort", "Incremental Sort"}:
            sort_method = node.get("Sort Method")
            sort_keys = node.get("Sort Key", [])
            sort_space_used = node.get("Sort Space Used")
            sort_space_type = node.get("Sort Space Type")

            is_disk_sort = (
                isinstance(sort_space_type, str)
                and sort_space_type.lower() == "disk"
            )

            findings.append({
                "type": "sort_operation",
                "severity": "warning" if is_disk_sort else "info",
                "title": f"{node_type} operation detected",
                "description": (
                    "PostgreSQL is using disk-based temporary storage "
                    "for sorting. This may increase I/O overhead."
                    if is_disk_sort
                    else
                    "PostgreSQL is performing a sort operation. "
                    "Its resource usage should be reviewed for large datasets."
                ),
                "sort_method": sort_method,
                "sort_keys": sort_keys,
                "sort_space_used": sort_space_used,
                "sort_space_type": sort_space_type,
                "recommendation": (
                    "Investigate whether the sort can be reduced through "
                    "appropriate indexing, query changes, or memory "
                    "configuration. Review workload impact before "
                    "changing database settings."
                    if is_disk_sort
                    else
                    "Review the sort keys and query filters. "
                    "Check whether an appropriate index could reduce "
                    "the sorting work."
                ),
            })

        # Join operation detection.
        join_types = {
            "Nested Loop",
            "Hash Join",
            "Merge Join",
        }

        if node_type in join_types:
            join_description = {
                "Nested Loop": (
                    "PostgreSQL is using a nested loop join. "
                    "For each row from the outer input, it processes "
                    "the inner input. This can be efficient when the "
                    "outer input is small and the inner input is "
                    "efficiently accessed."
                ),
                "Hash Join": (
                    "PostgreSQL is using a hash join. It builds a hash "
                    "table from one input and probes it using the other. "
                    "Review memory usage and input sizes for large joins."
                ),
                "Merge Join": (
                    "PostgreSQL is using a merge join. It combines "
                    "inputs ordered by their join keys. Review whether "
                    "the required ordering introduces additional sorting."
                ),
            }

            recommendation = {
                "Nested Loop": (
                    "Review the estimated row counts of both inputs. "
                    "Check whether the inner input has an appropriate "
                    "index when the outer input contains many rows."
                ),
                "Hash Join": (
                    "Review the sizes of both inputs and hash memory "
                    "usage. Check whether the hash operation spills "
                    "to disk before considering configuration changes."
                ),
                "Merge Join": (
                    "Review the join keys and input ordering. Check "
                    "whether existing indexes or sorting operations "
                    "affect the cost of preparing the inputs."
                ),
            }

            hash_batches = node.get("Hash Batches")
            hash_peak_memory = node.get("Peak Memory Usage")
            sort_keys = node.get("Sort Key")

            findings.append({
                "type": "join_operation",
                "severity": "info",
                "title": f"{node_type} detected",
                "description": join_description[node_type],
                "estimated_cost": node.get("Total Cost"),
                "estimated_rows": node.get("Plan Rows"),
                "join_condition": (
                    node.get("Hash Cond")
                    or node.get("Merge Cond")
                    or node.get("Join Filter")
                ),
                "hash_batches": hash_batches,
                "hash_peak_memory": hash_peak_memory,
                "sort_keys": sort_keys,
                "recommendation": recommendation[node_type],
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
