"""AI Teacher FastAPI Application Entry Point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import config
from backend.api.v1.router import router as v1_router

# Create FastAPI application
app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    debug=config.DEBUG,
    description="AI Teacher Production Backend - FastAPI + PostgreSQL + Ollama",
)

# CORS middleware - configured for production but permissive for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include versioned API routes
app.include_router(v1_router)


# Root endpoint
@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint returning basic application info."""
    return {
        "message": "AI Teacher Backend",
        "version": config.APP_VERSION,
        "status": "running",
    }


# Health endpoint
@app.get(f"{config.API_V1_STR}/health", include_in_schema=False)
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": config.APP_VERSION,
        "ollama_base_url": config.OLLAMA_BASE_URL,
        "database": "disconnected",  # Placeholder - not connected yet
    }