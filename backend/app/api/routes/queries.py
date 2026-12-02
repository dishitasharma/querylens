
from fastapi import APIRouter, HTTPException
from app.services.plan_comparator import compare_execution_plans
from app.schemas.query import (
    QueryValidationRequest,
    BenchmarkRequest,
    CompareQueriesRequest,
)
from app.services.sql_parser import validate_sql
from app.services.explain_analyzer import get_execution_plan
from app.services.plan_analyzer import analyze_execution_plan
from app.services.performance_analyzer import analyze_performance
from app.services.recommendation_engine import generate_recommendations
from app.services.benchmark_service import (
    run_benchmark,
    validate_benchmark_request,
)


router = APIRouter(prefix="/api/v1/queries", tags=["Queries"])


@router.post("/validate")
def validate_query(request: QueryValidationRequest):
    return validate_sql(request.sql)


@router.post("/explain")
def explain_query(request: QueryValidationRequest):
    validation_result = validate_sql(request.sql)

    if not validation_result["valid"]:
        return validation_result

    execution_result = get_execution_plan(request.sql)

    if not execution_result["success"]:
        return execution_result

    execution_plan = execution_result["execution_plan"]

    analysis_result = analyze_execution_plan(execution_plan)

    performance_result = analyze_performance(execution_plan)

    recommendation_result = generate_recommendations(
        performance_result.get("findings", [])
    )

    return {
        "success": True,
        "execution_plan": execution_plan,
        "analysis": analysis_result,
        "performance": performance_result,
        "recommendations": recommendation_result,
        "message": "Query execution plan generated, analyzed, and recommendations generated successfully.",
    }


@router.post("/benchmark")
def benchmark_query(request: BenchmarkRequest):
    validation_result = validate_benchmark_request(
        request.sql,
        repetitions=request.repetitions,
    )

    if not validation_result["valid"]:
        raise HTTPException(
            status_code=400,
            detail=validation_result["message"],
        )

    result = run_benchmark(
        request.sql,
        repetitions=request.repetitions,
    )

    if not result["success"]:
        raise HTTPException(
            status_code=500,
            detail=result["message"],
        )

    return result

@router.post("/compare")
def compare_queries(request: CompareQueriesRequest):
    # Validate the original query.
    before_validation = validate_sql(request.before_sql)

    if not before_validation["valid"]:
        return {
            "success": False,
            "stage": "before_validation",
            "message": "Original query validation failed.",
            "details": before_validation,
        }

    # Validate the modified query.
    after_validation = validate_sql(request.after_sql)

    if not after_validation["valid"]:
        return {
            "success": False,
            "stage": "after_validation",
            "message": "Modified query validation failed.",
            "details": after_validation,
        }

    # Generate the original execution plan.
    before_result = get_execution_plan(request.before_sql)

    if not before_result["success"]:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate original query plan: "
                   f"{before_result.get('message', 'Unknown error')}",
        )

    # Generate the modified execution plan.
    after_result = get_execution_plan(request.after_sql)

    if not after_result["success"]:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate modified query plan: "
                   f"{after_result.get('message', 'Unknown error')}",
        )

    # Compare both execution plans using the existing service.
    comparison_result = compare_execution_plans(
        before_result["execution_plan"],
        after_result["execution_plan"],
    )

    return comparison_result