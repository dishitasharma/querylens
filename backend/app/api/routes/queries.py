
from fastapi import APIRouter

from app.schemas.query import QueryValidationRequest
from app.services.sql_parser import validate_sql
from app.services.explain_analyzer import get_execution_plan


router = APIRouter(
    prefix="/api/v1/queries",
    tags=["Queries"]
)


@router.post("/validate")
def validate_query(request: QueryValidationRequest):

    return validate_sql(request.sql)

@router.post("/explain")
def explain_query(request: QueryValidationRequest):

    # First validate the submitted SQL.
    validation_result = validate_sql(request.sql)

    if not validation_result["valid"]:
        return validation_result

    # Generate the PostgreSQL execution plan.
    return get_execution_plan(request.sql)