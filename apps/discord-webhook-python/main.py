ABOUTME: Main FastAPI application for Discord webhook integration
ABOUTME: Handles Discord webhook events and processes content submissions

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
from contextlib import asynccontextmanager

from app.api.webhook import router as webhook_router
from app.config.settings import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("Starting Discord webhook integration service")
    yield
    logger.info("Shutting down Discord webhook integration service")

# Create FastAPI application
app = FastAPI(
    title="Discord Webhook Integration",
    description="FastAPI service for processing Discord webhook events and content submissions",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include webhook routes
app.include_router(webhook_router, prefix="/api/webhooks", tags=["webhooks"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Discord Webhook Integration API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "discord-webhook-integration"}

if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=settings.debug
    )