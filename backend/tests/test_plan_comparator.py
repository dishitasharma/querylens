
from app.services.plan_comparator import compare_execution_plans


def test_compare_seq_scan_with_index_scan():
    before_plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Relation Name": "querylens_demo_customers",
                "Startup Cost": 0,
                "Total Cost": 398,
                "Plan Rows": 20,
            }
        }
    ]

    after_plan = [
        {
            "Plan": {
                "Node Type": "Index Scan",
                "Relation Name": "querylens_demo_customers",
                "Index Name": "idx_querylens_demo_customers_status",
                "Startup Cost": 0.29,
                "Total Cost": 8.95,
                "Plan Rows": 20,
            }
        }
    ]

    result = compare_execution_plans(before_plan, after_plan)

    assert result["success"] is True

    comparison = result["comparison"]

    assert comparison["before"]["node_type"] == "Seq Scan"
    assert comparison["after"]["node_type"] == "Index Scan"
    assert comparison["scan_changed"] is True
    assert comparison["cost_reduction_percent"] == 97.75
    assert comparison["improved"] is True


def test_compare_plans_with_no_cost_change():
    plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Total Cost": 100,
                "Plan Rows": 50,
            }
        }
    ]

    result = compare_execution_plans(plan, plan)

    assert result["success"] is True
    assert result["comparison"]["scan_changed"] is False
    assert result["comparison"]["cost_reduction_percent"] == 0
    assert result["comparison"]["improved"] is False


def test_compare_plans_with_higher_after_cost():
    before_plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Total Cost": 100,
            }
        }
    ]

    after_plan = [
        {
            "Plan": {
                "Node Type": "Index Scan",
                "Total Cost": 150,
            }
        }
    ]

    result = compare_execution_plans(before_plan, after_plan)

    assert result["success"] is True
    assert result["comparison"]["cost_reduction_percent"] == -50
    assert result["comparison"]["improved"] is False


def test_compare_empty_execution_plans():
    result = compare_execution_plans([], [])

    assert result["success"] is False
    assert result["comparison"] is None


def test_compare_invalid_execution_plan_format():
    result = compare_execution_plans("invalid", [])

    assert result["success"] is False
    assert result["comparison"] is None


def test_compare_execution_plans_without_root_node():
    before_plan = [{"Unexpected": "data"}]
    after_plan = [{"Plan": {"Node Type": "Result"}}]

    result = compare_execution_plans(before_plan, after_plan)

    assert result["success"] is False
    assert result["comparison"] is None


def test_compare_nested_plan_node_changes():
    before_plan = [
        {
            "Plan": {
                "Node Type": "Nested Loop",
                "Total Cost": 200,
                "Plan Rows": 100,
                "Plans": [
                    {
                        "Node Type": "Seq Scan",
                        "Relation Name": "customers",
                        "Total Cost": 100,
                        "Plan Rows": 100,
                    },
                    {
                        "Node Type": "Index Scan",
                        "Relation Name": "orders",
                        "Index Name": "orders_customer_idx",
                        "Total Cost": 10,
                        "Plan Rows": 1,
                    },
                ],
            }
        }
    ]

    after_plan = [
        {
            "Plan": {
                "Node Type": "Nested Loop",
                "Total Cost": 50,
                "Plan Rows": 100,
                "Plans": [
                    {
                        "Node Type": "Index Scan",
                        "Relation Name": "customers",
                        "Index Name": "customers_status_idx",
                        "Total Cost": 5,
                        "Plan Rows": 100,
                    },
                    {
                        "Node Type": "Index Scan",
                        "Relation Name": "orders",
                        "Index Name": "orders_customer_idx",
                        "Total Cost": 10,
                        "Plan Rows": 1,
                    },
                ],
            }
        }
    ]

    result = compare_execution_plans(before_plan, after_plan)

    assert result["success"] is True

    comparison = result["comparison"]

    assert comparison["before"]["node_type"] == "Nested Loop"
    assert comparison["after"]["node_type"] == "Nested Loop"
    assert comparison["scan_changed"] is True
    assert comparison["cost_reduction_percent"] == 75.0
    assert comparison["improved"] is True

    assert comparison["before"]["nodes"][1]["node_type"] == "Seq Scan"
    assert comparison["after"]["nodes"][1]["node_type"] == "Index Scan"

