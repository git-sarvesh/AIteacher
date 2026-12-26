"""AI Teacher API v1 Router."""

from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["v1"])

# Include auth routes
from backend.api.v1.auth import router as auth_router  # noqa: E402

router.include_router(auth_router, prefix="/auth")


@router.get("/health", include_in_schema=False)
async def health():
    """Health check endpoint for API v1."""
    return {"status": "healthy", "version": "0.1.0"}