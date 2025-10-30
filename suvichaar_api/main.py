"""FastAPI main application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from suvichaar_api.config import LOG_LEVEL
from suvichaar_api.routers import (
    combined_router,
    image_router,
    ocr_router,
    seo_router,
    structure_router,
    template_router,
    tts_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events (startup/shutdown)."""
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="Suvichaar Builder API",
    description="FastAPI service for generating dynamic educational web stories with GPT, DALL·E, TTS, and template filling",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ocr_router.router)
app.include_router(combined_router.router)  # Combined: topic + files in one request
app.include_router(structure_router.router)
app.include_router(image_router.router)
app.include_router(seo_router.router)
app.include_router(tts_router.router)
app.include_router(template_router.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Suvichaar Builder API",
        "version": "1.0.0",
        "endpoints": {
            "ocr": "/ocr/",
            "generate_from_input": "/generate-from-input/ (topic + files in one request)",
            "generate_structure": "/generate-structure/",
            "generate_images": "/generate-images/",
            "generate_seo": "/generate-seo/",
            "generate_tts": "/generate-tts/",
            "fill_template": "/fill-template/",
            "docs": "/docs",
            "openapi": "/openapi.json"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}
