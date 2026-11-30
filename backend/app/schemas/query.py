
from pydantic import BaseModel, Field


class QueryValidationRequest(BaseModel):
    sql: str = Field(
        min_length=1,
        max_length=10000,
        description="PostgreSQL SQL query to validate."
    )
