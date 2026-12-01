
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app


client = TestClient(app)


@patch("app.api.routes.queries.run_benchmark")
def test_benchmark_endpoint_success(mock_run_benchmark):
    mock_run_benchmark.return_value = {
        "success": True,
        "repetitions": 3,
        "execution_times_ms": [10.0, 20.0, 15.0],
        "minimum_execution_time_ms": 10.0,
        "maximum_execution_time_ms": 20.0,
        "median_execution_time_ms": 15.0,
        "total_buffer_metrics": {
            "shared_hit_blocks": 300,
            "shared_read_blocks": 60,
            "shared_dirtied_blocks": 15,
            "shared_written_blocks": 6,
        },
        "message": "Benchmark completed successfully.",
    }

    response = client.post(
        "/api/v1/queries/benchmark",
        json={
            "sql": "SELECT * FROM public.querylens_demo_customers",
            "repetitions": 3,
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["median_execution_time_ms"] == 15.0

    mock_run_benchmark.assert_called_once_with(
        "SELECT * FROM public.querylens_demo_customers",
        repetitions=3,
    )


@patch("app.api.routes.queries.run_benchmark")
def test_benchmark_endpoint_rejects_invalid_sql(mock_run_benchmark):
    response = client.post(
        "/api/v1/queries/benchmark",
        json={
            "sql": "SELECT * FROM public.users",
            "repetitions": 3,
        },
    )

    assert response.status_code == 400
    assert "not approved" in response.json()["detail"].lower()
    mock_run_benchmark.assert_not_called()


@patch("app.api.routes.queries.run_benchmark")
def test_benchmark_endpoint_rejects_invalid_repetitions(mock_run_benchmark):
    response = client.post(
        "/api/v1/queries/benchmark",
        json={
            "sql": "SELECT * FROM public.querylens_demo_customers",
            "repetitions": 10,
        },
    )

    assert response.status_code == 422
    mock_run_benchmark.assert_not_called()


@patch("app.api.routes.queries.run_benchmark")
def test_benchmark_endpoint_handles_execution_failure(mock_run_benchmark):
    mock_run_benchmark.return_value = {
        "success": False,
        "message": "Unable to execute the benchmark query.",
    }

    response = client.post(
        "/api/v1/queries/benchmark",
        json={
            "sql": "SELECT * FROM public.querylens_demo_customers",
            "repetitions": 3,
        },
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Unable to execute the benchmark query."
    )
