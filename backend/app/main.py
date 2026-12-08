"""FastAPI entrypoint for API Sentinel AI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.config import get_settings
from backend.app.models.database import init_db
from backend.app.routes.api import router as api_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


settings = get_settings()

app = FastAPI(
    title="API Sentinel AI",
    description="Intelligent API Failure Diagnosis Assistant — HCLTech Future Ready AI Engineer Hackathon",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.exception_handler(Exception)
async def safe_exception_handler(_request: Request, _exc: Exception):
    """Prevent leaking internal stack traces or sensitive values in API error responses."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal diagnostic error occurred while processing the request."},
    )


app.include_router(api_router)
