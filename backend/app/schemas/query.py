
from pydantic import BaseModel, Field


class QueryValidationRequest(BaseModel):
    sql: str = Field(
        min_length=1,
        max_length=10000,
        description="PostgreSQL SQL query to validate."
    )


class BenchmarkRequest(BaseModel):
    sql: str = Field(
        min_length=1,
        max_length=10000,
        description="PostgreSQL SELECT query to benchmark."
    )

    repetitions: int = Field(
        default=3,
        ge=1,
        le=3,
        description="Number of benchmark repetitions (1-3)."
    )


class CompareQueriesRequest(BaseModel):
    before_sql: str = Field(
        min_length=1,
        max_length=10000,
        description="Original PostgreSQL SELECT query."
    )

    after_sql: str = Field(
        min_length=1,
        max_length=10000,
        description="Modified PostgreSQL SELECT query."
    )
