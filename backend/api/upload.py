"""
MetaClean Pro - File Upload API

Handles secure file uploads with validation, size limits, and sandboxing.

Endpoints:
- POST /upload - Single file upload
- POST /upload/multiple - Multiple file upload
- POST /upload/batch - Batch upload with directory structure
- GET /upload/{job_id} - Get upload status
- DELETE /upload/{job_id} - Cancel upload and cleanup

Security:
- File type validation (magic bytes + extension)
- Size limit enforcement
- Filename sanitization
- Path traversal prevention
- Automatic cleanup
"""

import os
import json
import uuid
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status, Depends
from fastapi.responses import JSONResponse
import aiofiles

from config import settings
from utils.logger import get_logger
from utils.file_handler import (
    validate_file,
    sanitize_filename,
    save_upload_file,
    create_job_metadata,
    get_job_metadata,
    delete_job
)
from api.auth import require_auth, optional_auth_dependency

logger = get_logger(__name__)
router = APIRouter()


# ============================================================================
# UPLOAD ENDPOINTS
# ============================================================================

@router.post("/upload")
async def upload_single_file(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    session: Optional[Dict] = Depends(optional_auth_dependency)
):
    """
    Upload a single file for metadata analysis/scrubbing.
    
    Args:
        file: The file to upload
        description: Optional description for the upload job
    
    Returns:
        JSON with job_id, file info, and upload status
    
    Raises:
        400: Invalid file type or size
        500: Server error during upload
    """
    job_id = str(uuid.uuid4())
    
    try:
        logger.info(f"📤 Upload started - Job: {job_id}, File: {file.filename}")
        
        # Validate file
        validation_result = await validate_file(file)
        if not validation_result["valid"]:
            logger.warning(f"❌ Validation failed: {validation_result['error']}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": validation_result["error"],
                    "file": file.filename
                }
            )
        
        # Save file
        saved_path, file_info = await save_upload_file(file, job_id)
        
        # Create job metadata
        job_data = {
            "job_id": job_id,
            "status": "uploaded",
            "file_count": 1,
            "files": [file_info],
            "description": description,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        await create_job_metadata(job_id, job_data)
        
        logger.info(f"✅ Upload complete - Job: {job_id}")
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "success": True,
                "message": "File uploaded successfully",
                "job_id": job_id,
                "file": {
                    "original_name": file_info["original_name"],
                    "size": file_info["size"],
                    "type": file_info["type"],
                    "category": file_info["category"]
                },
                "next_steps": {
                    "analyze": f"/api/analyze/{job_id}",
                    "scrub": f"/api/scrub/{job_id}"
                }
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Upload error - Job: {job_id}, Error: {e}", exc_info=True)
        
        # Cleanup on error
        try:
            await delete_job(job_id)
        except:
            pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to upload file",
                "message": str(e)
            }
        )


@router.post("/upload/multiple")
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    description: Optional[str] = Form(None),
    session: Optional[Dict] = Depends(optional_auth_dependency)
):
    """
    Upload multiple files for batch processing.
    
    Args:
        files: List of files to upload
        description: Optional description for the batch job
    
    Returns:
        JSON with job_id, uploaded files info, and batch status
    
    Raises:
        400: Invalid files or batch size exceeded
        500: Server error during upload
    """
    job_id = str(uuid.uuid4())
    
    try:
        logger.info(f"📤 Batch upload started - Job: {job_id}, Files: {len(files)}")
        
        # Check batch size limit
        if len(files) > settings.MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": f"Batch size exceeds maximum of {settings.MAX_BATCH_SIZE} files",
                    "received": len(files)
                }
            )
        
        uploaded_files = []
        failed_files = []
        total_size = 0
        
        # Process each file
        for file in files:
            try:
                # Validate file
                validation_result = await validate_file(file)
                if not validation_result["valid"]:
                    failed_files.append({
                        "filename": file.filename,
                        "error": validation_result["error"]
                    })
                    continue
                
                # Save file
                saved_path, file_info = await save_upload_file(file, job_id)
                uploaded_files.append(file_info)
                total_size += file_info["size"]
                
            except Exception as e:
                logger.error(f"❌ Failed to upload {file.filename}: {e}")
                failed_files.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        # Check if any files were uploaded successfully
        if not uploaded_files:
            logger.warning(f"❌ No files uploaded successfully - Job: {job_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "No files were uploaded successfully",
                    "failed_files": failed_files
                }
            )
        
        # Create job metadata
        job_data = {
            "job_id": job_id,
            "status": "uploaded",
            "file_count": len(uploaded_files),
            "files": uploaded_files,
            "failed_files": failed_files,
            "total_size": total_size,
            "description": description,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        await create_job_metadata(job_id, job_data)
        
        logger.info(
            f"✅ Batch upload complete - Job: {job_id}, "
            f"Success: {len(uploaded_files)}, Failed: {len(failed_files)}"
        )
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "success": True,
                "message": f"Uploaded {len(uploaded_files)} of {len(files)} files",
                "job_id": job_id,
                "summary": {
                    "total_files": len(files),
                    "uploaded": len(uploaded_files),
                    "failed": len(failed_files),
                    "total_size": total_size
                },
                "files": [
                    {
                        "original_name": f["original_name"],
                        "size": f["size"],
                        "type": f["type"]
                    }
                    for f in uploaded_files
                ],
                "failed_files": failed_files if failed_files else None,
                "next_steps": {
                    "analyze": f"/api/batch/analyze/{job_id}",
                    "scrub": f"/api/batch/scrub/{job_id}"
                }
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Batch upload error - Job: {job_id}, Error: {e}", exc_info=True)
        
        # Cleanup on error
        try:
            await delete_job(job_id)
        except:
            pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to upload files",
                "message": str(e)
            }
        )


@router.get("/upload/{job_id}")
async def get_upload_status(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get upload job status and file information.
    
    Args:
        job_id: The job identifier
    
    Returns:
        JSON with job status and file details
    
    Raises:
        404: Job not found
    """
    try:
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
        
        return {
            "success": True,
            "job_id": job_id,
            "status": job_data.get("status"),
            "file_count": job_data.get("file_count", 0),
            "files": job_data.get("files", []),
            "created_at": job_data.get("created_at"),
            "updated_at": job_data.get("updated_at")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting job status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to retrieve job status"
            }
        )


@router.delete("/upload/{job_id}")
async def delete_upload(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Delete uploaded files and cleanup job.
    
    Args:
        job_id: The job identifier
    
    Returns:
        JSON confirmation of deletion
    
    Raises:
        404: Job not found
    """
    try:
        logger.info(f"🗑️  Deleting job: {job_id}")
        
        # Get job data first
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
        
        # Delete all files and metadata
        deleted = await delete_job(job_id)
        
        logger.info(f"✅ Job deleted: {job_id}")
        
        return {
            "success": True,
            "message": "Job deleted successfully",
            "job_id": job_id,
            "files_deleted": deleted.get("files_deleted", 0)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error deleting job: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to delete job"
            }
        )


@router.get("/upload/list/recent")
async def list_recent_uploads(limit: int = 10, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    List recent upload jobs.
    
    Args:
        limit: Maximum number of jobs to return (default 10)
    
    Returns:
        JSON list of recent jobs
    """
    try:
        jobs_dir = settings.JOBS_DIR
        job_files = sorted(
            jobs_dir.glob("*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:limit]
        
        recent_jobs = []
        
        for job_file in job_files:
            try:
                async with aiofiles.open(job_file, 'r') as f:
                    content = await f.read()
                    job_data = json.loads(content)
                    
                    recent_jobs.append({
                        "job_id": job_data.get("job_id"),
                        "status": job_data.get("status"),
                        "file_count": job_data.get("file_count", 0),
                        "created_at": job_data.get("created_at")
                    })
            except Exception as e:
                logger.error(f"Error reading job file {job_file}: {e}")
                continue
        
        return {
            "success": True,
            "count": len(recent_jobs),
            "jobs": recent_jobs
        }
        
    except Exception as e:
        logger.error(f"❌ Error listing recent uploads: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to list recent uploads"
            }
        )