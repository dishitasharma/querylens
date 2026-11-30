
from app.services.plan_analyzer import analyze_execution_plan


def test_analyze_simple_execution_plan():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Result",
                "Startup Cost": 0,
                "Total Cost": 0.01,
                "Plan Rows": 1,
                "Plan Width": 4,
            }
        }
    ]

    result = analyze_execution_plan(execution_plan)

    assert result["success"] is True
    assert result["summary"]["total_nodes"] == 1
    assert result["summary"]["node_types"] == ["Result"]
    assert result["summary"]["estimated_total_cost"] == 0.01
    assert result["summary"]["estimated_rows"] == 1


def test_analyze_nested_execution_plan():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Nested Loop",
                "Startup Cost": 0,
                "Total Cost": 25.5,
                "Plan Rows": 10,
                "Plans": [
                    {
                        "Node Type": "Seq Scan",
                        "Relation Name": "customers",
                        "Startup Cost": 0,
                        "Total Cost": 10,
                        "Plan Rows": 10,
                    },
                    {
                        "Node Type": "Index Scan",
                        "Relation Name": "orders",
                        "Startup Cost": 0.2,
                        "Total Cost": 1.5,
                        "Plan Rows": 1,
                    },
                ],
            }
        }
    ]

    result = analyze_execution_plan(execution_plan)

    assert result["success"] is True
    assert result["summary"]["total_nodes"] == 3
    assert result["summary"]["node_types"] == [
        "Nested Loop",
        "Seq Scan",
        "Index Scan",
    ]

    assert result["nodes"][1]["relation_name"] == "customers"
    assert result["nodes"][2]["relation_name"] == "orders"


def test_analyze_empty_execution_plan():
    result = analyze_execution_plan([])

    assert result["success"] is False
    assert result["summary"] is None
    assert result["nodes"] == []


def test_analyze_invalid_execution_plan_format():
    result = analyze_execution_plan("invalid")

    assert result["success"] is False
    assert result["summary"] is None
    assert result["nodes"] == []


def test_analyze_execution_plan_without_valid_nodes():
    result = analyze_execution_plan([{"Unexpected": "data"}])

    assert result["success"] is False
    assert result["summary"] is None
    assert result["nodes"] == []
