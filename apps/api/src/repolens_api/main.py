"""FastAPI application entry point."""

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from repolens_api import APP_NAME, SERVICE_NAME, __version__
from repolens_api.api import router as api_router
from repolens_api.errors import install_error_handlers
from repolens_api.readiness import check_dependencies
from repolens_api.schemas import HealthResponse, ReadinessChecksResponse, ReadinessResponse
from repolens_api.settings import get_settings

settings = get_settings()

app = FastAPI(
    title=APP_NAME,
    version=__version__,
    debug=settings.debug,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin.rstrip("/")],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
install_error_handlers(app)
app.include_router(api_router)


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Check API health",
    tags=["system"],
)
def get_health() -> HealthResponse:
    """Return the API's current health status."""
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=__version__,
    )


@app.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Check API dependency readiness",
    tags=["system"],
)
async def get_readiness(response: Response) -> ReadinessResponse:
    """Return bounded, non-sensitive database and Redis readiness states."""
    database, redis = await check_dependencies()
    ready = database == "ok" and redis == "ok"
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        service=SERVICE_NAME,
        version=__version__,
        checks=ReadinessChecksResponse(database=database, redis=redis),
    )
