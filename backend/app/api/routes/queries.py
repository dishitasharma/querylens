
from fastapi import APIRouter

from app.schemas.query import QueryValidationRequest
from app.services.sql_parser import validate_sql


router = APIRouter(
    prefix="/api/v1/queries",
    tags=["Queries"]
)


@router.post("/validate")
def validate_query(request: QueryValidationRequest):

    return validate_sql(request.sql)
