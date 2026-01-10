"""
MetaClean Pro - Metadata Scrubbing API

Handles irreversible metadata removal from files while preserving content integrity.

Endpoints:
- POST /scrub/{job_id} - Scrub metadata from uploaded files
- GET /scrub/{job_id}/download - Download scrubbed file(s)
- GET /scrub/{job_id}/status - Get scrubbing status
- GET /scrub/{job_id}/verification - Get before/after verification report
- GET /scrub/{job_id}/compare - Get side-by-side comparison

Features:
- Never modifies original files
- Preserves visual/content integrity
- Generates clean copies with metadata removed
- Creates verification reports
- Supports individual and batch downloads
"""

import os
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, status, BackgroundTasks, Depends
from fastapi.responses import FileResponse, StreamingResponse
import aiofiles

from config import settings
from utils.logger import get_logger
from utils.file_handler import get_job_metadata, update_job_metadata
from processors.image import ImageProcessor
from processors.pdf import PDFProcessor
from processors.office import OfficeProcessor
from utils.report import generate_verification_report
from api.auth import require_auth, optional_auth_dependency

logger = get_logger(__name__)
router = APIRouter()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def scrub_file(file_info: Dict, analysis_result: Dict, job_id: str) -> Dict:
    """
    Scrub metadata from a single file.
    
    Args:
        file_info: File information dictionary
        analysis_result: Analysis results for this file
        job_id: Job identifier
    
    Returns:
        Dictionary with scrubbing results and output file info
    """
    original_path = file_info["saved_path"]
    category = file_info["category"]
    
    try:
        logger.info(f"🧹 Scrubbing {category} file: {file_info['original_name']}")
        
        # Select appropriate processor
        if category == "image":
            processor = ImageProcessor(original_path)
        elif category == "pdf":
            processor = PDFProcessor(original_path)
        elif category == "office":
            processor = OfficeProcessor(original_path)
        else:
            raise ValueError(f"Unsupported file category: {category}")
        
        # Generate output filename
        original_name = Path(file_info["original_name"])
        clean_name = f"{original_name.stem}_clean{original_name.suffix}"
        output_path = settings.PROCESSED_DIR / job_id / clean_name
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Scrub metadata
        metadata_removed = await processor.scrub_metadata(str(output_path))
        
        # Verify scrubbing
        verification = await verify_scrubbing(original_path, str(output_path), category)
        
        # Get file size of cleaned file
        clean_size = output_path.stat().st_size
        size_reduction = file_info["size"] - clean_size
        
        result = {
            "file_id": file_info["file_id"],
            "original_name": file_info["original_name"],
            "clean_name": clean_name,
            "category": category,
            "original_size": file_info["size"],
            "clean_size": clean_size,
            "size_reduction": size_reduction,
            "size_reduction_percent": round((size_reduction / file_info["size"]) * 100, 2),
            "output_path": str(output_path),
            "scrubbed_at": datetime.utcnow().isoformat(),
            "metadata_removed": metadata_removed,
            "verification": verification,
            "status": "success"
        }
        
        logger.info(
            f"✅ Scrubbing complete: {file_info['original_name']} "
            f"(Removed {len(metadata_removed)} metadata fields, "
            f"Size reduced by {result['size_reduction_percent']}%)"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Scrubbing failed for {file_info['original_name']}: {e}", exc_info=True)
        return {
            "file_id": file_info["file_id"],
            "original_name": file_info["original_name"],
            "error": str(e),
            "status": "failed",
            "scrubbed_at": datetime.utcnow().isoformat()
        }


async def verify_scrubbing(original_path: str, clean_path: str, category: str) -> Dict:
    """
    Verify that metadata was successfully removed.
    
    Args:
        original_path: Path to original file
        clean_path: Path to cleaned file
        category: File category (image, pdf, office)
    
    Returns:
        Verification results dictionary
    """
    try:
        # Extract metadata from cleaned file
        if category == "image":
            processor = ImageProcessor(clean_path)
        elif category == "pdf":
            processor = PDFProcessor(clean_path)
        elif category == "office":
            processor = OfficeProcessor(clean_path)
        else:
            return {"verified": False, "error": "Unsupported category"}
        
        clean_metadata = await processor.extract_metadata()
        
        # Check for remaining sensitive metadata
        remaining_issues = []
        
        if clean_metadata.get("gps_coordinates"):
            remaining_issues.append("GPS coordinates still present")
        
        if clean_metadata.get("author"):
            remaining_issues.append("Author information still present")
        
        if clean_metadata.get("company"):
            remaining_issues.append("Company information still present")
        
        if clean_metadata.get("device_info"):
            remaining_issues.append("Device information still present")
        
        verified = len(remaining_issues) == 0
        
        return {
            "verified": verified,
            "remaining_issues": remaining_issues if not verified else None,
            "clean_metadata_count": len(clean_metadata),
            "message": "All sensitive metadata removed" if verified else "Some metadata remains"
        }
        
    except Exception as e:
        logger.error(f"❌ Verification failed: {e}", exc_info=True)
        return {
            "verified": False,
            "error": str(e)
        }


async def create_batch_archive(job_id: str, scrub_results: List[Dict]) -> str:
    """
    Create ZIP archive with all scrubbed files.
    
    Args:
        job_id: Job identifier
        scrub_results: List of scrubbing results
    
    Returns:
        Path to created ZIP file
    """
    zip_path = settings.PROCESSED_DIR / f"{job_id}_clean.zip"
    
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_STORED) as zipf:
            for result in scrub_results:
                if result.get("status") == "success" and result.get("output_path"):
                    output_path = Path(result["output_path"])
                    if output_path.exists():
                        zipf.write(output_path, arcname=result["clean_name"])
        
        logger.info(f"📦 Created ZIP archive: {zip_path}")
        return str(zip_path)
        
    except Exception as e:
        logger.error(f"❌ Failed to create ZIP archive: {e}", exc_info=True)
        raise


# ============================================================================
# SCRUBBING ENDPOINTS
# ============================================================================

@router.post("/scrub/{job_id}")
async def scrub_metadata(job_id: str, background_tasks: BackgroundTasks, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Scrub metadata from uploaded and analyzed file(s).
    
    Args:
        job_id: Job identifier
        background_tasks: FastAPI background tasks
    
    Returns:
        JSON with scrubbing status and results
    
    Raises:
        404: Job not found
        400: Job not analyzed yet or invalid status
    """
    try:
        logger.info(f"🧹 Starting metadata scrubbing for job: {job_id}")
        
        # Get job metadata
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "Job not found",
                    "job_id": job_id
                }
            )
        
        # Check job status
        if job_data.get("status") not in ["analyzed", "scrubbed"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": f"Job must be analyzed first (current status: {job_data.get('status')})",
                    "message": "Please run analysis first: POST /api/analyze/{job_id}"
                }
            )
        
        # Update status to scrubbing
        job_data["status"] = "scrubbing"
        job_data["scrubbing_started_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        # Scrub all files
        files = job_data.get("files", [])
        analysis_results = job_data.get("analysis_results", [])
        scrub_results = []
        
        for i, file_info in enumerate(files):
            analysis_result = analysis_results[i] if i < len(analysis_results) else {}
            result = await scrub_file(file_info, analysis_result, job_id)
            scrub_results.append(result)
        
        # Create ZIP archive for batch/all results
        zip_path = None
        successful_scrubs = [r for r in scrub_results if r.get("status") == "success"]
        if successful_scrubs:
            try:
                zip_path = await create_batch_archive(job_id, successful_scrubs)
            except Exception as e:
                logger.error(f"Failed to create ZIP archive: {e}")
        
        # Update job with scrubbing results
        job_data["status"] = "scrubbed"
        job_data["scrubbing_completed_at"] = datetime.utcnow().isoformat()
        job_data["scrub_results"] = scrub_results
        job_data["zip_archive"] = zip_path
        
        # Calculate statistics
        successful = len([r for r in scrub_results if r.get("status") == "success"])
        failed = len([r for r in scrub_results if r.get("status") == "failed"])
        total_size_reduction = sum(r.get("size_reduction", 0) for r in scrub_results if r.get("status") == "success")
        
        job_data["scrub_statistics"] = {
            "total_files": len(scrub_results),
            "successful": successful,
            "failed": failed,
            "total_size_reduction_bytes": total_size_reduction
        }
        
        await update_job_metadata(job_id, job_data)
        
        logger.info(
            f"✅ Scrubbing complete for job: {job_id} "
            f"(Success: {successful}/{len(scrub_results)})"
        )
        
        return {
            "success": True,
            "message": "Metadata scrubbing completed",
            "job_id": job_id,
            "statistics": job_data["scrub_statistics"],
            "results": scrub_results,
            "download_url": f"/api/scrub/{job_id}/download",
            "verification_url": f"/api/scrub/{job_id}/verification"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Scrubbing error for job {job_id}: {e}", exc_info=True)
        
        # Update job status to error
        try:
            job_data = await get_job_metadata(job_id)
            if job_data:
                job_data["status"] = "error"
                job_data["error"] = str(e)
                await update_job_metadata(job_id, job_data)
        except:
            pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Scrubbing failed",
                "message": str(e)
            }
        )


@router.get("/scrub/{job_id}/download")
async def download_scrubbed_files(job_id: str, file_index: int = None, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Download scrubbed file(s).
    
    Args:
        job_id: Job identifier
        file_index: Optional file index for batch jobs (downloads single file)
    
    Returns:
        File download response (single file or ZIP archive)
    
    Raises:
        404: Job or file not found
        400: Scrubbing not completed
    """
    try:
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "Job not found"
                }
            )
        
        if job_data.get("status") != "scrubbed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "Scrubbing not completed",
                    "current_status": job_data.get("status"),
                    "message": "Please run scrubbing first: POST /api/scrub/{job_id}"
                }
            )
        
        scrub_results = job_data.get("scrub_results", [])
        
        # Single file download
        if file_index is not None:
            if file_index >= len(scrub_results):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={
                        "success": False,
                        "error": "File index out of range"
                    }
                )
            
            result = scrub_results[file_index]
            if result.get("status") != "success":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "success": False,
                        "error": f"File scrubbing failed: {result.get('error')}"
                    }
                )
            
            file_path = Path(result["output_path"])
            if not file_path.exists():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={
                        "success": False,
                        "error": "Scrubbed file not found"
                    }
                )
            
            logger.info(f"📥 Downloading single file: {result['clean_name']}")
            
            return FileResponse(
                path=str(file_path),
                filename=result["clean_name"],
                media_type="application/octet-stream"
            )
        
        # All results download (ZIP)
        else:
            zip_path = job_data.get("zip_archive")
            
            if not zip_path or not Path(zip_path).exists():
                # Try to regenerate if missing
                successful_scrubs = [r for r in scrub_results if r.get("status") == "success"]
                if successful_scrubs:
                    zip_path = await create_batch_archive(job_id, successful_scrubs)
                else:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail={
                            "success": False,
                            "error": "No successfully scrubbed files to download"
                        }
                    )
            
            logger.info(f"📥 Downloading ZIP archive for job: {job_id}")
            
            return FileResponse(
                path=zip_path,
                filename=f"metaclean_{job_id}.zip",
                media_type="application/zip"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Download error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to download file"
            }
        )


@router.get("/scrub/{job_id}/status")
async def get_scrubbing_status(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get scrubbing status and statistics.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON with scrubbing status and statistics
    """
    try:
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "Job not found"
                }
            )
        
        return {
            "success": True,
            "job_id": job_id,
            "status": job_data.get("status"),
            "scrubbed_at": job_data.get("scrubbing_completed_at"),
            "statistics": job_data.get("scrub_statistics", {}),
            "results": job_data.get("scrub_results", [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to retrieve status"
            }
        )


@router.get("/scrub/{job_id}/verification")
async def get_verification_report(job_id: str, format: str = "json", session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get verification report showing before/after comparison.
    
    Args:
        job_id: Job identifier
        format: Report format (json, txt, pdf)
    
    Returns:
        Verification report in requested format
    """
    try:
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "Job not found"
                }
            )
        
        if job_data.get("status") != "scrubbed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "Scrubbing not completed"
                }
            )
        
        # Generate verification report
        report = await generate_verification_report(job_data, format)
        
        if format == "json":
            return report
        
        elif format == "txt":
            return StreamingResponse(
                iter([report]),
                media_type="text/plain",
                headers={
                    "Content-Disposition": f"attachment; filename={job_id}_verification.txt"
                }
            )
        
        elif format == "pdf":
            # PDF generation would require additional library (reportlab)
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail={
                    "success": False,
                    "error": "PDF format not yet implemented",
                    "message": "Use 'json' or 'txt' format instead"
                }
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": f"Unsupported format: {format}",
                    "supported_formats": ["json", "txt"]
                }
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error generating report: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to generate verification report"
            }
        )


@router.get("/scrub/{job_id}/compare")
async def compare_before_after(job_id: str, file_index: int = 0, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get side-by-side comparison of original vs scrubbed metadata.
    
    Args:
        job_id: Job identifier
        file_index: File index for batch jobs
    
    Returns:
        JSON with before/after metadata comparison
    """
    try:
        job_data = await get_job_metadata(job_id)
        
        if not job_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "Job not found"
                }
            )
        
        analysis_results = job_data.get("analysis_results", [])
        scrub_results = job_data.get("scrub_results", [])
        
        if file_index >= len(analysis_results) or file_index >= len(scrub_results):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "File index out of range"
                }
            )
        
        analysis = analysis_results[file_index]
        scrub = scrub_results[file_index]
        
        return {
            "success": True,
            "job_id": job_id,
            "file_index": file_index,
            "file_name": analysis.get("original_name"),
            "before": {
                "metadata": analysis.get("metadata", {}),
                "risk_score": analysis.get("risk_assessment", {}).get("score", 0),
                "privacy_leaks": analysis.get("privacy_leaks", {})
            },
            "after": {
                "metadata_removed": scrub.get("metadata_removed", []),
                "verification": scrub.get("verification", {}),
                "size_reduction": scrub.get("size_reduction_percent", 0)
            },
            "summary": {
                "fields_removed": len(scrub.get("metadata_removed", [])),
                "verified_clean": scrub.get("verification", {}).get("verified", False),
                "size_saved": f"{scrub.get('size_reduction_percent', 0)}%"
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error comparing files: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to generate comparison"
            }
        )