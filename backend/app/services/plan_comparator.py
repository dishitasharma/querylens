
def compare_execution_plans(
    before_plan: list,
    after_plan: list,
) -> dict:
    """
    Compare two PostgreSQL JSON execution plans, including
    nested nodes, and identify changes in scan strategy
    and estimated planner cost.
    """

    if (
        not isinstance(before_plan, list)
        or not isinstance(after_plan, list)
        or not before_plan
        or not after_plan
    ):
        return {
            "success": False,
            "comparison": None,
            "message": "Both execution plans must be valid and non-empty.",
        }

    def extract_plan_metrics(execution_plan):
        if not isinstance(execution_plan[0], dict):
            return None

        root_plan = execution_plan[0].get("Plan")

        if not isinstance(root_plan, dict):
            return None

        nodes = []

        def traverse(node):
            if not isinstance(node, dict):
                return

            nodes.append({
                "node_type": node.get("Node Type"),
                "startup_cost": node.get("Startup Cost"),
                "total_cost": node.get("Total Cost"),
                "plan_rows": node.get("Plan Rows"),
                "index_name": node.get("Index Name"),
                "relation_name": node.get("Relation Name"),
            })

            for child in node.get("Plans", []):
                traverse(child)

        traverse(root_plan)

        return {
            "node_type": root_plan.get("Node Type"),
            "root_node_type": root_plan.get("Node Type"),
            "startup_cost": root_plan.get("Startup Cost"),
            "total_cost": root_plan.get("Total Cost"),
            "plan_rows": root_plan.get("Plan Rows"),
            "index_name": root_plan.get("Index Name"),
            "relation_name": root_plan.get("Relation Name"),
            "nodes": nodes,
        }

    before = extract_plan_metrics(before_plan)
    after = extract_plan_metrics(after_plan)

    if before is None or after is None:
        return {
            "success": False,
            "comparison": None,
            "message": "Unable to extract metrics from execution plans.",
        }

    before_cost = before["total_cost"]
    after_cost = after["total_cost"]

    cost_reduction_percent = None

    if (
        isinstance(before_cost, (int, float))
        and not isinstance(before_cost, bool)
        and isinstance(after_cost, (int, float))
        and not isinstance(after_cost, bool)
        and before_cost > 0
    ):
        cost_reduction_percent = round(
            ((before_cost - after_cost) / before_cost) * 100,
            2,
        )

    before_node_types = [
        node["node_type"] for node in before["nodes"]
    ]

    after_node_types = [
        node["node_type"] for node in after["nodes"]
    ]

    scan_changed = before_node_types != after_node_types

    improved = None

    if cost_reduction_percent is not None:
        improved = cost_reduction_percent > 0

    comparison = {
        "before": before,
        "after": after,
        "scan_changed": scan_changed,
        "cost_reduction_percent": cost_reduction_percent,
        "improved": improved,
    }

    return {
        "success": True,
        "comparison": comparison,
        "message": "Execution plans compared successfully.",
    }
