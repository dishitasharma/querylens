
def analyze_execution_plan(execution_plan: list) -> dict:
    """
    Extract structured information from a PostgreSQL JSON execution plan.

    This initial version focuses on identifying plan nodes and
    collecting their estimated costs and row counts.
    """

    if not execution_plan:
        return {
            "success": False,
            "summary": None,
            "nodes": [],
            "message": "Execution plan is empty.",
        }

    if not isinstance(execution_plan, list):
        return {
            "success": False,
            "summary": None,
            "nodes": [],
            "message": "Invalid execution plan format.",
        }

    nodes = []

    def traverse_plan(node):
        if not isinstance(node, dict):
            return

        nodes.append({
            "node_type": node.get("Node Type"),
            "relation_name": node.get("Relation Name"),
            "startup_cost": node.get("Startup Cost"),
            "total_cost": node.get("Total Cost"),
            "plan_rows": node.get("Plan Rows"),
            "actual_rows": node.get("Actual Rows"),
        })

        for child in node.get("Plans", []):
            traverse_plan(child)

    for plan_item in execution_plan:
        if not isinstance(plan_item, dict):
            continue

        root_plan = plan_item.get("Plan")

        if isinstance(root_plan, dict):
            traverse_plan(root_plan)

    if not nodes:
        return {
            "success": False,
            "summary": None,
            "nodes": [],
            "message": "No valid plan nodes were found.",
        }

    summary = {
        "total_nodes": len(nodes),
        "node_types": list(dict.fromkeys(
            node["node_type"]
            for node in nodes
            if node["node_type"]
        )),
        "estimated_total_cost": nodes[0]["total_cost"],
        "estimated_rows": nodes[0]["plan_rows"],
    }

    return {
        "success": True,
        "summary": summary,
        "nodes": nodes,
        "message": "Execution plan analyzed successfully.",
    }
