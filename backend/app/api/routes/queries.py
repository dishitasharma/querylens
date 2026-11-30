
from fastapi import APIRouter

from app.schemas.query import QueryValidationRequest
from app.services.sql_parser import validate_sql
from app.services.explain_analyzer import get_execution_plan
from app.services.plan_analyzer import analyze_execution_plan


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

    analysis_result = analyze_execution_plan(
        execution_result["execution_plan"]
    )

    return {
        "success": analysis_result["success"],
        "execution_plan": execution_result["execution_plan"],
        "analysis": analysis_result,
        "message": "Query execution plan generated and analyzed successfully.",
    }
