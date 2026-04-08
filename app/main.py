"""
FastAPI Main Application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import os
from dotenv import load_dotenv

# Load local environment variables when present; Render injects its own env vars.
load_dotenv()
load_dotenv(".env.dev")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("Starting Wound Care Backend...")
    yield
    logger.info("Shutting down Wound Care Backend...")


# Create FastAPI app
app = FastAPI(
    title="Wound Care Classification API",
    description="API for wound infection classification using ML",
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


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Wound Care Classification API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "wound-care-backend"
    }


# Import and include routers (to be created)
# from app.api import jobs, detections, health
# app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["jobs"])
# app.include_router(detections.router, prefix="/api/v1/detections", tags=["detections"])
# app.include_router(health.router, prefix="/api/v1/health", tags=["health"])


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("PORT", os.getenv("API_PORT", 8000)))
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True
    )
