"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from repolens_api import APP_NAME, SERVICE_NAME, __version__
from repolens_api.api import router as api_router
from repolens_api.errors import install_error_handlers
from repolens_api.schemas import HealthResponse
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
