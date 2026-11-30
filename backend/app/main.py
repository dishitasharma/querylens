
from fastapi import FastAPI

app = FastAPI(
    title="QueryLens API",
    description="Intelligent PostgreSQL Query Analysis and Optimization Platform",
    version="0.1.0",
)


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
