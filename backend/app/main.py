
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg

from app.database import get_database_connection
from app.api.routes.queries import router as queries_router


app = FastAPI(
    title="QueryLens API",
    description="Intelligent PostgreSQL Query Analysis and Optimization Platform",
    version="0.1.0",
)


# Allow the Next.js frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)


app.include_router(queries_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to QueryLens API",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "QueryLens API",
    }


@app.get("/api/v1/database/health")
def database_health_check():

    try:
        with get_database_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()

        return {
            "status": "connected",
            "database": "querylens",
            "test_query_result": result[0],
        }

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the QueryLens database.",
        )
