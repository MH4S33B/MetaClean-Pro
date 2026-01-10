"""
MetaClean Pro - Production-Grade Metadata Scrubber
Backend Entry Point
"""

import os
import sys

# ============================================================================
# CRITICAL: Mock numpy to prevent experimental build crashes on Python 3.14
# ============================================================================
sys.modules['numpy'] = None

import logging
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

# Add backend directory to path
# Add backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from utils.logger import setup_logging, get_logger
from utils.file_handler import cleanup_old_files
from utils.security import get_security_headers

# Import API routers
from api.upload import router as upload_router
from api.analyze import router as analyze_router
from api.scrub import router as scrub_router
from api.batch import router as batch_router
from api.auth import router as auth_router

# Initialize logging
setup_logging()
logger = get_logger(__name__)


# ============================================================================
# STARTUP AND SHUTDOWN HANDLERS
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown tasks.
    Handles directory creation and automatic cleanup scheduling.
    """
    logger.info("=" * 80)
    logger.info("🚀 MetaClean Pro - Starting Application")
    logger.info("=" * 80)
    
    # Create required directories
    directories = [
        settings.UPLOAD_DIR,
        settings.PROCESSED_DIR,
        settings.JOBS_DIR,
        settings.SESSIONS_DIR,
        settings.REPORTS_DIR
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        logger.info(f"✓ Directory ready: {directory}")
    
    # Clean up any existing temporary files on startup
    logger.info("🧹 Cleaning up old temporary files...")
    await cleanup_old_files(settings.UPLOAD_DIR, max_age_hours=0)
    await cleanup_old_files(settings.PROCESSED_DIR, max_age_hours=0)
    await cleanup_old_files(settings.JOBS_DIR, max_age_hours=24)
    
    # Start background cleanup task
    cleanup_task = asyncio.create_task(periodic_cleanup())
    
    logger.info("✅ Application startup complete")
    logger.info(f"📊 Max file size: {settings.MAX_FILE_SIZE_MB}MB")
    logger.info(f"🔒 Security mode: {'ENABLED' if settings.ENABLE_AUTH else 'DISABLED'}")
    logger.info(f"🌐 CORS origins: {settings.ALLOWED_ORIGINS}")
    
    yield
    
    # Shutdown tasks
    logger.info("🛑 MetaClean Pro - Shutting down...")
    cleanup_task.cancel()
    
    # Final cleanup
    logger.info("🧹 Final cleanup of temporary files...")
    await cleanup_old_files(settings.UPLOAD_DIR, max_age_hours=0)
    await cleanup_old_files(settings.PROCESSED_DIR, max_age_hours=0)
    
    logger.info("✅ Shutdown complete")


async def periodic_cleanup():
    """
    Background task that periodically cleans up old files.
    Runs every hour to remove files older than configured retention period.
    """
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour
            
            logger.info("⏰ Running periodic cleanup...")
            
            # Clean uploads older than 1 hour
            deleted_uploads = await cleanup_old_files(
                settings.UPLOAD_DIR, 
                max_age_hours=settings.CLEANUP_HOURS
            )
            
            # Clean processed files older than 2 hours
            deleted_processed = await cleanup_old_files(
                settings.PROCESSED_DIR, 
                max_age_hours=settings.CLEANUP_HOURS * 2
            )
            
            # Clean old job metadata (24 hours)
            deleted_jobs = await cleanup_old_files(
                settings.JOBS_DIR, 
                max_age_hours=24
            )
            
            total_deleted = deleted_uploads + deleted_processed + deleted_jobs
            
            if total_deleted > 0:
                logger.info(f"🗑️  Cleaned up {total_deleted} old files")
            else:
                logger.debug("✓ No old files to clean up")
                
        except asyncio.CancelledError:
            logger.info("⏹️  Cleanup task cancelled")
            break
        except Exception as e:
            logger.error(f"❌ Error in periodic cleanup: {e}", exc_info=True)


# ============================================================================
# FASTAPI APPLICATION SETUP
# ============================================================================

app = FastAPI(
    title="MetaClean Pro API",
    description=(
        "Production-grade metadata scrubber and analyzer for privacy and OPSEC. "
        "Supports images (JPEG, PNG), PDFs, and Office documents. "
        "Zero telemetry, air-gapped processing, comprehensive threat detection."
    ),
    version="1.0.0",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)


# ============================================================================
# MIDDLEWARE CONFIGURATION
# ============================================================================

# CORS - Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"]
)

# Trusted Host - Prevent Host Header attacks
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )


# Custom middleware for request logging and security
@app.middleware("http")
async def security_and_logging_middleware(request: Request, call_next):
    """
    Custom middleware for:
    1. Request/response logging
    2. Security headers
    3. Request timing
    4. Error handling
    """
    start_time = datetime.now()
    request_id = f"{start_time.timestamp():.6f}"
    
    # Log incoming request
    logger.info(
        f"📥 [{request_id}] {request.method} {request.url.path} "
        f"from {request.client.host if request.client else 'unknown'}"
    )
    
    try:
        response = await call_next(request)
        
        # Add security headers from security utility
        security_headers = get_security_headers()
        for header, value in security_headers.items():
            response.headers[header] = value
        
        # Add request ID
        response.headers["X-Request-ID"] = request_id
        
        # Remove server header for security
        if "server" in response.headers:
            del response.headers["server"]
        
        # Log response
        duration = (datetime.now() - start_time).total_seconds()
        logger.info(
            f"📤 [{request_id}] {response.status_code} "
            f"completed in {duration:.3f}s"
        )
        
        return response
        
    except Exception as e:
        duration = (datetime.now() - start_time).total_seconds()
        logger.error(
            f"❌ [{request_id}] Error processing request: {str(e)} "
            f"(after {duration:.3f}s)",
            exc_info=True
        )
        raise


# ============================================================================
# EXCEPTION HANDLERS
# ============================================================================

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Handle 404 errors with custom JSON response."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "success": False,
            "error": "Resource not found",
            "path": str(request.url.path)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Handle 500 errors with custom JSON response."""
    logger.error(f"Internal server error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again."
        }
    )


@app.exception_handler(413)
async def request_entity_too_large_handler(request: Request, exc):
    """Handle file too large errors."""
    return JSONResponse(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        content={
            "success": False,
            "error": "File too large",
            "message": f"Maximum file size is {settings.MAX_FILE_SIZE_MB}MB"
        }
    )


# ============================================================================
# API ROUTES
# ============================================================================

# Health check endpoint
@app.get("/api/health", tags=["System"])
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    Returns system status and basic statistics.
    """
    return {
        "status": "healthy",
        "service": "MetaClean Pro",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "storage": {
            "uploads_dir": str(settings.UPLOAD_DIR.exists()),
            "processed_dir": str(settings.PROCESSED_DIR.exists())
        }
    }


# Root endpoint removed to allow frontend static files



# Include API routers
app.include_router(upload_router, prefix="/api", tags=["Upload"])
app.include_router(analyze_router, prefix="/api", tags=["Analysis"])
app.include_router(scrub_router, prefix="/api", tags=["Scrubbing"])
app.include_router(batch_router, prefix="/api", tags=["Batch Processing"])

# Optional authentication router
if settings.ENABLE_AUTH:
    app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])


# ============================================================================
# STATIC FILE SERVING (Frontend)
# ============================================================================

# Serve frontend static files
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")
    logger.info(f"✓ Serving frontend from: {frontend_path}")
else:
    logger.warning(f"⚠️ Frontend directory not found at: {frontend_path}")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    """
    Development server entry point.
    For production, use: uvicorn backend.main:app --host 0.0.0.0 --port 8000
    """
    
    logger.info("🚀 Starting MetaClean Pro in DEVELOPMENT mode")
    logger.info("=" * 80)
    logger.info("⚠️  WARNING: Do not use this in production!")
    logger.info("⚠️  Use: uvicorn backend.main:app --host 0.0.0.0 --port 8000")
    logger.info("=" * 80)
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level="info",
        access_log=True
    )