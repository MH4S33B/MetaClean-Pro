"""
MetaClean Pro - Batch Processing API

Handles batch operations with progress tracking and recursive directory processing.

Endpoints:
- POST /batch/analyze/{job_id} - Analyze multiple files with progress
- POST /batch/scrub/{job_id} - Scrub multiple files with progress
- POST /batch/process/{job_id} - Analyze + Scrub in one operation
- GET /batch/progress/{job_id} - Get real-time progress
- GET /batch/summary/{job_id} - Get batch processing summary
- POST /batch/cancel/{job_id} - Cancel ongoing batch operation

Features:
- Async parallel processing
- Real-time progress tracking
- Error resilience (continues on individual failures)
- Partial success handling
- Resource management
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from fastapi import APIRouter, HTTPException, status, BackgroundTasks, Depends
from fastapi.responses import JSONResponse

from config import settings
from utils.logger import get_logger
from utils.file_handler import get_job_metadata, update_job_metadata
from processors.image import ImageProcessor
from processors.pdf import PDFProcessor
from processors.office import OfficeProcessor
from processors.detector import ThreatDetector
from api.auth import require_auth, optional_auth_dependency

logger = get_logger(__name__)
router = APIRouter()

# Store for tracking active batch jobs
active_jobs = {}


# ============================================================================
# PROGRESS TRACKING
# ============================================================================

class BatchProgress:
    """Track batch processing progress."""
    
    def __init__(self, job_id: str, total_files: int, operation: str):
        self.job_id = job_id
        self.total_files = total_files
        self.operation = operation
        self.current = 0
        self.successful = 0
        self.failed = 0
        self.errors = []
        self.start_time = datetime.utcnow()
        self.is_cancelled = False
    
    def update(self, success: bool, error: str = None):
        """Update progress counters."""
        self.current += 1
        if success:
            self.successful += 1
        else:
            self.failed += 1
            if error:
                self.errors.append(error)
    
    def get_progress(self) -> Dict:
        """Get current progress as dictionary."""
        elapsed = (datetime.utcnow() - self.start_time).total_seconds()
        percent = (self.current / self.total_files * 100) if self.total_files > 0 else 0
        
        # Estimate time remaining
        if self.current > 0:
            avg_time_per_file = elapsed / self.current
            remaining_files = self.total_files - self.current
            eta_seconds = avg_time_per_file * remaining_files
        else:
            eta_seconds = 0
        
        return {
            "job_id": self.job_id,
            "operation": self.operation,
            "status": "cancelled" if self.is_cancelled else ("completed" if self.current >= self.total_files else "processing"),
            "progress": {
                "current": self.current,
                "total": self.total_files,
                "percent": round(percent, 2),
                "successful": self.successful,
                "failed": self.failed
            },
            "timing": {
                "elapsed_seconds": round(elapsed, 2),
                "eta_seconds": round(eta_seconds, 2),
                "started_at": self.start_time.isoformat()
            },
            "errors": self.errors[-5:] if self.errors else []  # Last 5 errors
        }
    
    def cancel(self):
        """Mark job as cancelled."""
        self.is_cancelled = True


# ============================================================================
# BATCH PROCESSING FUNCTIONS
# ============================================================================

async def batch_analyze_files(job_id: str, files: List[Dict]) -> Dict:
    """
    Analyze multiple files in batch with progress tracking.
    
    Args:
        job_id: Job identifier
        files: List of file information dictionaries
    
    Returns:
        Dictionary with batch analysis results
    """
    progress = BatchProgress(job_id, len(files), "analyze")
    active_jobs[job_id] = progress
    
    results = []
    
    try:
        # Process files with controlled concurrency
        semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_TASKS)
        
        async def process_with_semaphore(file_info):
            async with semaphore:
                if progress.is_cancelled:
                    return None
                
                try:
                    result = await analyze_single_file(file_info, job_id)
                    progress.update(True)
                    return result
                except Exception as e:
                    logger.error(f"Error analyzing {file_info['original_name']}: {e}")
                    progress.update(False, str(e))
                    return {
                        "file_id": file_info["file_id"],
                        "original_name": file_info["original_name"],
                        "error": str(e),
                        "status": "failed"
                    }
        
        # Process all files concurrently
        tasks = [process_with_semaphore(f) for f in files]
        results = await asyncio.gather(*tasks)
        results = [r for r in results if r is not None]  # Filter cancelled
        
    finally:
        # Clean up active job tracker
        if job_id in active_jobs:
            del active_jobs[job_id]
    
    return {
        "results": results,
        "summary": progress.get_progress()
    }


async def batch_scrub_files(job_id: str, files: List[Dict], analysis_results: List[Dict]) -> Dict:
    """
    Scrub multiple files in batch with progress tracking.
    
    Args:
        job_id: Job identifier
        files: List of file information dictionaries
        analysis_results: List of analysis results
    
    Returns:
        Dictionary with batch scrubbing results
    """
    progress = BatchProgress(job_id, len(files), "scrub")
    active_jobs[job_id] = progress
    
    results = []
    
    try:
        # Process files with controlled concurrency
        semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_TASKS)
        
        async def process_with_semaphore(file_info, analysis_result):
            async with semaphore:
                if progress.is_cancelled:
                    return None
                
                try:
                    result = await scrub_single_file(file_info, analysis_result, job_id)
                    progress.update(True)
                    return result
                except Exception as e:
                    logger.error(f"Error scrubbing {file_info['original_name']}: {e}")
                    progress.update(False, str(e))
                    return {
                        "file_id": file_info["file_id"],
                        "original_name": file_info["original_name"],
                        "error": str(e),
                        "status": "failed"
                    }
        
        # Process all files concurrently
        tasks = [
            process_with_semaphore(files[i], analysis_results[i])
            for i in range(len(files))
        ]
        results = await asyncio.gather(*tasks)
        results = [r for r in results if r is not None]  # Filter cancelled
        
    finally:
        # Clean up active job tracker
        if job_id in active_jobs:
            del active_jobs[job_id]
    
    return {
        "results": results,
        "summary": progress.get_progress()
    }


async def analyze_single_file(file_info: Dict, job_id: str) -> Dict:
    """Analyze a single file (used by batch processor)."""
    file_path = file_info["saved_path"]
    category = file_info["category"]
    
    # Select appropriate processor
    if category == "image":
        processor = ImageProcessor(file_path)
    elif category == "pdf":
        processor = PDFProcessor(file_path)
    elif category == "office":
        processor = OfficeProcessor(file_path)
    else:
        raise ValueError(f"Unsupported file category: {category}")
    
    # Extract metadata
    metadata = await processor.extract_metadata()
    
    # Run threat detection
    detector = ThreatDetector(file_path, category)
    threats = await detector.detect_threats()
    
    # Calculate risk score (simplified)
    risk_score = min(
        len(str(metadata)) // 10 +  # More metadata = higher risk
        (30 if metadata.get("gps_coordinates") else 0) +
        (20 if threats.get("macros_detected") else 0) +
        (25 if threats.get("steganography_indicators") else 0),
        100
    )
    
    return {
        "file_id": file_info["file_id"],
        "original_name": file_info["original_name"],
        "category": category,
        "metadata": metadata,
        "threats": threats,
        "risk_assessment": {
            "score": risk_score,
            "level": "CRITICAL" if risk_score >= 75 else "HIGH" if risk_score >= 50 else "MEDIUM" if risk_score >= 25 else "LOW"
        },
        "analyzed_at": datetime.utcnow().isoformat(),
        "status": "success"
    }


async def scrub_single_file(file_info: Dict, analysis_result: Dict, job_id: str) -> Dict:
    """Scrub a single file (used by batch processor)."""
    original_path = file_info["saved_path"]
    category = file_info["category"]
    
    # Select appropriate processor
    if category == "image":
        processor = ImageProcessor(original_path)
    elif category == "pdf":
        processor = PDFProcessor(original_path)
    elif category == "office":
        processor = OfficeProcessor(original_path)
    else:
        raise ValueError(f"Unsupported file category: {category}")
    
    # Generate output path
    original_name = Path(file_info["original_name"])
    clean_name = f"{original_name.stem}_clean{original_name.suffix}"
    output_path = settings.PROCESSED_DIR / job_id / clean_name
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Scrub metadata
    metadata_removed = await processor.scrub_metadata(str(output_path))
    
    # Get file sizes
    clean_size = output_path.stat().st_size
    size_reduction = file_info["size"] - clean_size
    
    return {
        "file_id": file_info["file_id"],
        "original_name": file_info["original_name"],
        "clean_name": clean_name,
        "category": category,
        "output_path": str(output_path),
        "size_reduction": size_reduction,
        "size_reduction_percent": round((size_reduction / file_info["size"]) * 100, 2),
        "metadata_removed": metadata_removed,
        "scrubbed_at": datetime.utcnow().isoformat(),
        "status": "success"
    }


# ============================================================================
# BATCH ENDPOINTS
# ============================================================================

@router.post("/batch/analyze/{job_id}")
async def batch_analyze(job_id: str, background_tasks: BackgroundTasks, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Analyze multiple files in batch with progress tracking.
    
    Args:
        job_id: Job identifier from upload
        background_tasks: FastAPI background tasks
    
    Returns:
        JSON with batch analysis initiation status
    """
    try:
        logger.info(f"🔍 Starting batch analysis for job: {job_id}")
        
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"success": False, "error": "Job not found"}
            )
        
        files = job_data.get("files", [])
        
        if len(files) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"success": False, "error": "No files to analyze"}
            )
        
        # Update job status
        job_data["status"] = "analyzing"
        job_data["batch_started_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        # Start batch processing
        batch_result = await batch_analyze_files(job_id, files)
        
        # Update job with results
        job_data["status"] = "analyzed"
        job_data["analysis_results"] = batch_result["results"]
        job_data["batch_summary"] = batch_result["summary"]
        job_data["batch_completed_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        logger.info(f"✅ Batch analysis complete: {job_id}")
        
        return {
            "success": True,
            "message": "Batch analysis completed",
            "job_id": job_id,
            "summary": batch_result["summary"],
            "results_url": f"/api/analyze/{job_id}/results"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Batch analysis error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": str(e)}
        )


@router.post("/batch/scrub/{job_id}")
async def batch_scrub(job_id: str, background_tasks: BackgroundTasks, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Scrub multiple files in batch with progress tracking.
    
    Args:
        job_id: Job identifier
        background_tasks: FastAPI background tasks
    
    Returns:
        JSON with batch scrubbing initiation status
    """
    try:
        logger.info(f"🧹 Starting batch scrubbing for job: {job_id}")
        
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"success": False, "error": "Job not found"}
            )
        
        if job_data.get("status") != "analyzed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "Files must be analyzed first",
                    "message": "Please run batch analysis first"
                }
            )
        
        files = job_data.get("files", [])
        analysis_results = job_data.get("analysis_results", [])
        
        # Update job status
        job_data["status"] = "scrubbing"
        job_data["scrub_batch_started_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        # Start batch scrubbing
        batch_result = await batch_scrub_files(job_id, files, analysis_results)
        
        # Update job with results
        job_data["status"] = "scrubbed"
        job_data["scrub_results"] = batch_result["results"]
        job_data["scrub_batch_summary"] = batch_result["summary"]
        job_data["scrub_batch_completed_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        logger.info(f"✅ Batch scrubbing complete: {job_id}")
        
        return {
            "success": True,
            "message": "Batch scrubbing completed",
            "job_id": job_id,
            "summary": batch_result["summary"],
            "download_url": f"/api/scrub/{job_id}/download"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Batch scrubbing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": str(e)}
        )


@router.post("/batch/process/{job_id}")
async def batch_process(job_id: str, background_tasks: BackgroundTasks, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Analyze and scrub in one operation (convenience endpoint).
    
    Args:
        job_id: Job identifier
        background_tasks: FastAPI background tasks
    
    Returns:
        JSON with complete processing results
    """
    try:
        logger.info(f"⚡ Starting full batch processing for job: {job_id}")
        
        # Run analysis
        await batch_analyze(job_id, background_tasks)
        
        # Run scrubbing
        await batch_scrub(job_id, background_tasks)
        
        job_data = await get_job_metadata(job_id)
        
        return {
            "success": True,
            "message": "Batch processing completed (analyze + scrub)",
            "job_id": job_id,
            "analysis_summary": job_data.get("batch_summary", {}),
            "scrub_summary": job_data.get("scrub_batch_summary", {}),
            "download_url": f"/api/scrub/{job_id}/download"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Batch processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": str(e)}
        )


@router.get("/batch/progress/{job_id}")
async def get_batch_progress(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get real-time progress for batch operation.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON with current progress status
    """
    try:
        # Check if job is actively processing
        if job_id in active_jobs:
            progress = active_jobs[job_id]
            return progress.get_progress()
        
        # Otherwise, check job metadata for completed status
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"success": False, "error": "Job not found"}
            )
        
        # Return completed status
        return {
            "job_id": job_id,
            "status": job_data.get("status", "unknown"),
            "message": "Job completed or not currently processing",
            "completed_at": job_data.get("batch_completed_at") or job_data.get("scrub_batch_completed_at")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting progress: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": "Failed to get progress"}
        )


@router.post("/batch/cancel/{job_id}")
async def cancel_batch(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Cancel ongoing batch operation.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON confirmation of cancellation
    """
    try:
        if job_id not in active_jobs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "No active batch operation found for this job"
                }
            )
        
        # Mark as cancelled
        progress = active_jobs[job_id]
        progress.cancel()
        
        logger.info(f"⏹️  Batch operation cancelled: {job_id}")
        
        # Update job metadata
        job_data = await get_job_metadata(job_id)
        if job_data:
            job_data["status"] = "cancelled"
            job_data["cancelled_at"] = datetime.utcnow().isoformat()
            await update_job_metadata(job_id, job_data)
        
        return {
            "success": True,
            "message": "Batch operation cancelled",
            "job_id": job_id,
            "progress": progress.get_progress()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error cancelling batch: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": "Failed to cancel operation"}
        )


@router.get("/batch/summary/{job_id}")
async def get_batch_summary(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get comprehensive summary of batch processing.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON with complete batch summary
    """
    try:
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"success": False, "error": "Job not found"}
            )
        
        return {
            "success": True,
            "job_id": job_id,
            "status": job_data.get("status"),
            "files": {
                "total": job_data.get("file_count", 0),
                "uploaded": len(job_data.get("files", [])),
                "analyzed": len(job_data.get("analysis_results", [])),
                "scrubbed": len(job_data.get("scrub_results", []))
            },
            "timing": {
                "created": job_data.get("created_at"),
                "batch_started": job_data.get("batch_started_at"),
                "batch_completed": job_data.get("batch_completed_at"),
                "scrub_started": job_data.get("scrub_batch_started_at"),
                "scrub_completed": job_data.get("scrub_batch_completed_at")
            },
            "summaries": {
                "analysis": job_data.get("batch_summary"),
                "scrubbing": job_data.get("scrub_batch_summary")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"success": False, "error": "Failed to get summary"}
        )