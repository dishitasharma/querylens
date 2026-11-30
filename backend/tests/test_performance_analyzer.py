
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
                        "Plan Rows": 100,
                    }
                ],
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 2
    assert result["findings"][1]["type"] == "sequential_scan"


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


def test_empty_execution_plan():
    result = analyze_performance([])

    assert result["success"] is False
    assert result["findings"] == []


def test_invalid_execution_plan():
    result = analyze_performance(None)

    assert result["success"] is False
    assert result["findings"] == []


def test_invalid_plan_node_is_ignored():
    execution_plan = [
        {
            "Plan": "invalid"
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 0


def test_sequential_scan_extracts_filter_information():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Seq Scan",
                "Relation Name": "customers",
                "Total Cost": 250.5,
                "Plan Rows": 50000,
                "Filter": "status = 'active'",
                "Rows Removed by Filter": 100,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    finding = result["findings"][0]

    assert finding["filter_condition"] == "status = 'active'"
    assert finding["rows_removed_by_filter"] == 100


def test_detect_sort_operation():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Sort",
                "Sort Key": ["customer_name"],
                "Total Cost": 300,
                "Plan Rows": 1000,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 1
    assert result["findings"][0]["type"] == "sort_operation"
    assert result["findings"][0]["severity"] == "info"


def test_detect_hash_join():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Hash Join",
                "Total Cost": 400,
                "Plan Rows": 5000,
                "Join Filter": "customers.id = orders.customer_id",
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 1
    assert result["findings"][0]["type"] == "join_operation"


def test_detect_disk_based_sort():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Sort",
                "Sort Key": ["customer_name"],
                "Sort Method": "external merge",
                "Sort Space Used": 2048,
                "Sort Space Type": "Disk",
                "Total Cost": 500,
                "Plan Rows": 20000,
            }
        }
    ]

    result = analyze_performance(execution_plan)

    assert result["success"] is True
    assert result["total_findings"] == 1

    finding = result["findings"][0]

    assert finding["type"] == "sort_operation"
    assert finding["severity"] == "warning"
    assert finding["sort_method"] == "external merge"
    assert finding["sort_space_type"] == "Disk"
    assert "disk-based" in finding["description"]


def test_detect_nested_loop_join():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Nested Loop",
                "Total Cost": 250,
                "Plan Rows": 100,
                "Join Filter": "customers.id = orders.customer_id",
            }
        }
    ]

    result = analyze_performance(execution_plan)
    finding = result["findings"][0]

    assert result["success"] is True
    assert finding["type"] == "join_operation"
    assert finding["title"] == "Nested Loop detected"
    assert "nested loop join" in finding["description"]
    assert "inner input" in finding["recommendation"]


def test_detect_hash_join_with_memory_information():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Hash Join",
                "Total Cost": 400,
                "Plan Rows": 5000,
                "Hash Cond": "customers.id = orders.customer_id",
                "Hash Batches": 4,
                "Peak Memory Usage": 2048,
            }
        }
    ]

    result = analyze_performance(execution_plan)
    finding = result["findings"][0]

    assert result["success"] is True
    assert finding["type"] == "join_operation"
    assert finding["title"] == "Hash Join detected"
    assert finding["join_condition"] == (
        "customers.id = orders.customer_id"
    )
    assert finding["hash_batches"] == 4
    assert finding["hash_peak_memory"] == 2048


def test_detect_merge_join_with_sort_keys():
    execution_plan = [
        {
            "Plan": {
                "Node Type": "Merge Join",
                "Total Cost": 350,
                "Plan Rows": 2000,
                "Merge Cond": "customers.id = orders.customer_id",
                "Sort Key": ["customers.id"],
            }
        }
    ]

    result = analyze_performance(execution_plan)
    finding = result["findings"][0]

    assert result["success"] is True
    assert finding["type"] == "join_operation"
    assert finding["title"] == "Merge Join detected"
    assert finding["join_condition"] == (
        "customers.id = orders.customer_id"
    )
    assert finding["sort_keys"] == ["customers.id"]
