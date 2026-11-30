
from app.services.performance_analyzer import analyze_performance


def test_detect_sequential_scan():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Relation Name": "customers",
                "Total Cost": 250.5,
                "Plan Rows": 50000,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 1
    assert result["findings"][0]["type"] == "sequential_scan"
    assert result["findings"][0]["title"] == (
        "Sequential scan on customers"
    )



def test_detect_nested_sequential_scan():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Nested Loop",
                "Plans": [
                    {
                        "Node Type": "Seq Scan",
                        "Relation Name": "customers",
                        "Total Cost": 100,
                        "Plan Rows": 1000,
                    },
                    {
                        "Node Type": "Index Scan",
                        "Relation Name": "orders",
                        "Total Cost": 5,
                        "Plan Rows": 1,
                    },
                ],
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 2

    finding_types = [
        finding["type"]
        for finding in result["findings"]
    ]

    assert "sequential_scan" in finding_types
    assert "join_operation" in finding_types



def test_no_findings_for_result_node():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Result",
                "Total Cost": 0.01,
                "Plan Rows": 1,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 0
    assert result["findings"] == []


def test_empty_execution_plan():
    result = analyze_performance([])

    assert result["success"] is False
    assert result["findings"] == []


def test_invalid_execution_plan():
    result = analyze_performance("invalid")

    assert result["success"] is False
    assert result["findings"] == []


def test_invalid_plan_node_is_ignored():
    result = analyze_performance([{"Unexpected": "data"}])

    assert result["success"] is True
    assert result["total_findings"] == 0
    assert result["findings"] == []

def test_sequential_scan_extracts_filter_information():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Relation Name": "customers",
                "Total Cost": 250.5,
                "Plan Rows": 500,
                "Filter": "(status = 'active')",
                "Rows Removed by Filter": 9500,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    finding = result["findings"][0]

    assert finding["filter_condition"] == "(status = 'active')"
    assert finding["rows_removed_by_filter"] == 9500


def test_detect_sort_operation():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Sort",
                "Startup Cost": 100,
                "Total Cost": 150,
                "Plan Rows": 1000,
                "Sort Key": ["customer_name"],
                "Sort Method": "quicksort",
                "Sort Space Used": 80,
                "Sort Space Type": "Memory",
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 1

    finding = result["findings"][0]

    assert finding["type"] == "sort_operation"
    assert finding["sort_method"] == "quicksort"
    assert finding["sort_keys"] == ["customer_name"]
    assert finding["sort_space_used"] == 80
    assert finding["sort_space_type"] == "Memory"


def test_detect_hash_join():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Hash Join",
                "Total Cost": 350.5,
                "Plan Rows": 5000,
                "Join Filter": "(customers.id = orders.customer_id)",
                "Plans": [
                    {
                        "Node Type": "Seq Scan",
                        "Relation Name": "customers",
                        "Total Cost": 100,
                        "Plan Rows": 1000,
                    },
                    {
                        "Node Type": "Hash",
                        "Total Cost": 50,
                        "Plan Rows": 500,
                    },
                ],
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True

    join_findings = [
        finding
        for finding in result["findings"]
        if finding["type"] == "join_operation"
    ]

    assert len(join_findings) == 1

    finding = join_findings[0]

    assert finding["title"] == "Hash Join detected"
    assert finding["estimated_cost"] == 350.5
    assert finding["estimated_rows"] == 5000
    assert finding["join_condition"] == (
        "(customers.id = orders.customer_id)"
    )
