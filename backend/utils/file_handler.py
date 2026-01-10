"""
MetaClean Pro - File Handler Utilities

Handles secure file operations, validation, and storage management.

Functions:
- File validation (type, size, magic bytes)
- Filename sanitization
- Secure file upload handling
- Job metadata management (JSON-based)
- Automatic cleanup of old files
- Path traversal prevention
"""

import os
import json
import asyncio
import uuid
import shutil
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple
import mimetypes

from fastapi import UploadFile
import aiofiles
from PIL.TiffImagePlugin import IFDRational

# import magic # CAUSES HANG ON WINDOWS
MAGIC_AVAILABLE = False
# try:
#     import magic
#     MAGIC_AVAILABLE = True
# except Exception:
#     MAGIC_AVAILABLE = False

from config import settings
from .logger import get_logger

logger = get_logger(__name__)


class MetaCleanEncoder(json.JSONEncoder):
    """
    Custom JSON encoder to handle non-serializable types from metadata.
    Handles: IFDRational, bytes, datetime, set
    """
    def default(self, obj):
        # Handle PIL-specific types
        if obj.__class__.__name__ == 'IFDRational':
            try:
                return float(obj)
            except:
                return str(obj)
        
        if isinstance(obj, bytes):
            return obj.decode('utf-8', errors='ignore')
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, set):
            return list(obj)
        if isinstance(obj, Path):
            return str(obj)
            
        # Fallback for any other non-serializable type
        try:
            return super().default(obj)
        except TypeError:
            return str(obj)


# ============================================================================
# FILE VALIDATION
# ============================================================================

async def validate_file(file: UploadFile) -> Dict:
    """
    Validate uploaded file for security and compatibility.
    
    Args:
        file: FastAPI UploadFile object
    
    Returns:
        Dictionary with validation result
    """
    try:
        # Check file size
        content = await file.read()
        file_size = len(content)
        await file.seek(0)  # Reset file pointer
        
        if file_size > settings.MAX_FILE_SIZE_BYTES:
            return {
                "valid": False,
                "error": f"File size ({file_size / (1024*1024):.2f}MB) exceeds maximum allowed size ({settings.MAX_FILE_SIZE_MB}MB)"
            }
        
        if file_size == 0:
            return {
                "valid": False,
                "error": "File is empty (0 bytes)"
            }
        
        # Validate filename
        if not file.filename:
            return {
                "valid": False,
                "error": "No filename provided"
            }
        
        # Check file extension
        file_ext = Path(file.filename).suffix.lower()
        if not settings.validate_file_extension(file.filename):
            return {
                "valid": False,
                "error": f"Unsupported file type: {file_ext}. Supported formats: {', '.join(settings.SUPPORTED_FORMATS)}"
            }
        
        # Validate MIME type check
        mime = None
        if MAGIC_AVAILABLE:
            try:
                mime = magic.from_buffer(content, mime=True)
            except Exception as e:
                logger.warning(f"Magic bytes detection failed: {e}")
        
        # Fallback if magic failed or unavailable
        if not mime:
            mime, _ = mimetypes.guess_type(file.filename)
            
        if mime:
            expected_mime = settings.MIME_TYPES.get(file_ext)
            
            # Special handling for Office formats (all are ZIP-based)
            if file_ext in [".docx", ".xlsx", ".pptx"]:
                # If magic detected zip, that's fine for office files
                if MAGIC_AVAILABLE and mime != "application/zip":
                    # Only strict check if we trust the magic source
                    pass 
            elif expected_mime and mime != expected_mime:
                 # Allow some MIME type variations
                if not (
                    (file_ext in [".jpg", ".jpeg"] and "image/jpeg" in mime) or
                    (file_ext == ".png" and "image/png" in mime) or
                    (file_ext == ".pdf" and "application/pdf" in mime)
                ):
                    logger.warning(f"MIME mismatch: Expected {expected_mime}, got {mime} for {file.filename}")

        
        # Check for dangerous filename patterns
        if contains_path_traversal(file.filename):
            return {
                "valid": False,
                "error": "Filename contains invalid characters or path traversal sequences"
            }
        
        logger.debug(f"✅ File validated: {file.filename} ({file_size} bytes)")
        
        return {
            "valid": True,
            "file_size": file_size,
            "file_type": file_ext,
            "mime_type": mime
        }
        
    except Exception as e:
        logger.error(f"❌ File validation error: {e}", exc_info=True)
        return {
            "valid": False,
            "error": f"Validation failed: {str(e)}"
        }


def contains_path_traversal(filename: str) -> bool:
    """
    Check if filename contains path traversal sequences.
    
    Args:
        filename: Filename to check
    
    Returns:
        True if suspicious patterns detected
    """
    dangerous_patterns = [
        "..", "/", "\\", "\0", "\n", "\r",
        "<", ">", "|", ":", "*", "?", '"'
    ]
    
    return any(pattern in filename for pattern in dangerous_patterns)


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent security issues.
    
    Args:
        filename: Original filename
    
    Returns:
        Sanitized filename
    """
    # Get file extension
    path = Path(filename)
    name = path.stem
    ext = path.suffix
    
    # Remove or replace dangerous characters
    name = re.sub(r'[^\w\s\-\.]', '_', name)
    name = re.sub(r'\s+', '_', name)
    name = name[:200]  # Limit length
    
    # Ensure we have a name
    if not name:
        name = f"file_{uuid.uuid4().hex[:8]}"
    
    return f"{name}{ext}"


# ============================================================================
# FILE UPLOAD HANDLING
# ============================================================================

async def save_upload_file(file: UploadFile, job_id: str) -> Tuple[Path, Dict]:
    """
    Save uploaded file to secure storage location.
    
    Args:
        file: FastAPI UploadFile object
        job_id: Job identifier for organizing files
    
    Returns:
        Tuple of (saved_path, file_info_dict)
    """
    try:
        # Create job-specific upload directory
        job_upload_dir = settings.UPLOAD_DIR / job_id
        job_upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Sanitize and create unique filename
        original_name = file.filename
        safe_name = sanitize_filename(original_name)
        
        # Add UUID prefix to ensure uniqueness
        file_id = uuid.uuid4().hex[:8]
        unique_name = f"{file_id}_{safe_name}"
        
        save_path = job_upload_dir / unique_name
        
        # Save file
        content = await file.read()
        async with aiofiles.open(save_path, 'wb') as f:
            await f.write(content)
        
        # Get file info
        file_info = {
            "file_id": file_id,
            "original_name": original_name,
            "saved_name": unique_name,
            "saved_path": str(save_path),
            "size": len(content),
            "type": Path(original_name).suffix.lower(),
            "category": settings.get_file_category(original_name),
            "uploaded_at": datetime.utcnow().isoformat()
        }
        
        logger.info(f"✅ File saved: {original_name} -> {save_path}")
        
        return save_path, file_info
        
    except Exception as e:
        logger.error(f"❌ Failed to save file: {e}", exc_info=True)
        raise


# ============================================================================
# JOB METADATA MANAGEMENT
# ============================================================================

async def create_job_metadata(job_id: str, job_data: Dict) -> Path:
    """
    Create job metadata file.
    
    Args:
        job_id: Job identifier
        job_data: Job data dictionary
    
    Returns:
        Path to created metadata file
    """
    try:
        job_file = settings.JOBS_DIR / f"{job_id}.json"
        
        # Ensure job_id is in the data
        job_data["job_id"] = job_id
        
        async with aiofiles.open(job_file, 'w') as f:
            await f.write(json.dumps(job_data, indent=2, cls=MetaCleanEncoder))
        
        logger.debug(f"✅ Job metadata created: {job_id}")
        
        return job_file
        
    except Exception as e:
        logger.error(f"❌ Failed to create job metadata: {e}", exc_info=True)
        raise


async def get_job_metadata(job_id: str) -> Optional[Dict]:
    """
    Retrieve job metadata.
    Includes retry logic to handle filesystem latency (OneDrive/Windows).
    
    Args:
        job_id: Job identifier
    
    Returns:
        Job data dictionary or None if not found
    """
    job_file = settings.JOBS_DIR / f"{job_id}.json"
    
    # Retry loop for filesystem race conditions
    max_retries = 5
    retry_delay = 0.2
    
    for attempt in range(max_retries):
        try:
            if not job_file.exists():
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    continue
                logger.debug(f"Job metadata not found: {job_id}")
                return None
            
            async with aiofiles.open(job_file, 'r') as f:
                content = await f.read()
                
                # Handle empty read (race condition where file created but empty)
                if not content.strip():
                     raise ValueError("Empty file content")
                     
                job_data = json.loads(content)
            
            return job_data
            
        except Exception as e:
            if attempt < max_retries - 1:
                logger.debug(f"⚠️ Retry {attempt+1}/{max_retries} reading metadata for {job_id}: {e}")
                await asyncio.sleep(retry_delay)
            else:
                logger.error(f"❌ Failed to read job metadata after {max_retries} attempts: {e}", exc_info=True)
                return None
    
    return None


async def update_job_metadata(job_id: str, job_data: Dict) -> bool:
    """
    Update job metadata.
    
    Args:
        job_id: Job identifier
        job_data: Updated job data
    
    Returns:
        True if successful
    """
    try:
        job_file = settings.JOBS_DIR / f"{job_id}.json"
        
        # Update timestamp
        job_data["updated_at"] = datetime.utcnow().isoformat()
        
        async with aiofiles.open(job_file, 'w') as f:
            await f.write(json.dumps(job_data, indent=2, cls=MetaCleanEncoder))
        
        logger.debug(f"✅ Job metadata updated: {job_id}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to update job metadata: {e}", exc_info=True)
        return False


async def delete_job(job_id: str) -> Dict:
    """
    Delete job and all associated files.
    
    Args:
        job_id: Job identifier
    
    Returns:
        Dictionary with deletion statistics
    """
    try:
        logger.info(f"🗑️  Deleting job: {job_id}")
        
        deleted_files = 0
        
        # Delete uploaded files
        upload_dir = settings.UPLOAD_DIR / job_id
        if upload_dir.exists():
            if settings.SECURE_DELETE:
                # Overwrite files before deletion (paranoid mode)
                for file_path in upload_dir.rglob("*"):
                    if file_path.is_file():
                        try:
                            # Overwrite with zeros
                            with open(file_path, 'wb') as f:
                                f.write(b'\x00' * file_path.stat().st_size)
                        except:
                            pass
            
            shutil.rmtree(upload_dir, ignore_errors=True)
            deleted_files += 1
        
        # Delete processed files
        processed_dir = settings.PROCESSED_DIR / job_id
        if processed_dir.exists():
            if settings.SECURE_DELETE:
                for file_path in processed_dir.rglob("*"):
                    if file_path.is_file():
                        try:
                            with open(file_path, 'wb') as f:
                                f.write(b'\x00' * file_path.stat().st_size)
                        except:
                            pass
            
            shutil.rmtree(processed_dir, ignore_errors=True)
            deleted_files += 1
        
        # Delete ZIP archive if exists
        zip_file = settings.PROCESSED_DIR / f"{job_id}_clean.zip"
        if zip_file.exists():
            if settings.SECURE_DELETE:
                try:
                    with open(zip_file, 'wb') as f:
                        f.write(b'\x00' * zip_file.stat().st_size)
                except:
                    pass
            
            zip_file.unlink()
            deleted_files += 1
        
        # Delete job metadata
        job_file = settings.JOBS_DIR / f"{job_id}.json"
        if job_file.exists():
            if settings.SECURE_DELETE:
                try:
                    with open(job_file, 'wb') as f:
                        f.write(b'\x00' * job_file.stat().st_size)
                except:
                    pass
            
            job_file.unlink()
            deleted_files += 1
        
        logger.info(f"✅ Job deleted: {job_id} ({deleted_files} items)")
        
        return {
            "success": True,
            "job_id": job_id,
            "files_deleted": deleted_files
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to delete job: {e}", exc_info=True)
        return {
            "success": False,
            "job_id": job_id,
            "error": str(e)
        }


# ============================================================================
# CLEANUP UTILITIES
# ============================================================================

async def cleanup_old_files(directory: Path, max_age_hours: int = 1) -> int:
    """
    Clean up files older than specified age.
    
    Args:
        directory: Directory to clean
        max_age_hours: Maximum age in hours (0 = delete all)
    
    Returns:
        Number of files deleted
    """
    try:
        if not directory.exists():
            return 0
        
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        deleted_count = 0
        
        # Find old files and directories
        for item in directory.iterdir():
            try:
                # Get modification time
                mtime = datetime.fromtimestamp(item.stat().st_mtime)
                
                if max_age_hours == 0 or mtime < cutoff_time:
                    if item.is_file():
                        # Secure delete if enabled
                        if settings.SECURE_DELETE:
                            try:
                                with open(item, 'wb') as f:
                                    f.write(b'\x00' * item.stat().st_size)
                            except:
                                pass
                        
                        item.unlink()
                        deleted_count += 1
                    
                    elif item.is_dir():
                        # Secure delete files in directory
                        if settings.SECURE_DELETE:
                            for file_path in item.rglob("*"):
                                if file_path.is_file():
                                    try:
                                        with open(file_path, 'wb') as f:
                                            f.write(b'\x00' * file_path.stat().st_size)
                                    except:
                                        pass
                        
                        shutil.rmtree(item, ignore_errors=True)
                        deleted_count += 1
                        
            except Exception as e:
                logger.debug(f"Error cleaning up {item}: {e}")
                continue
        
        if deleted_count > 0:
            logger.info(f"🧹 Cleaned up {deleted_count} items from {directory.name}")
        
        return deleted_count
        
    except Exception as e:
        logger.error(f"❌ Cleanup failed for {directory}: {e}", exc_info=True)
        return 0


async def get_directory_size(directory: Path) -> int:
    """
    Calculate total size of directory.
    
    Args:
        directory: Directory path
    
    Returns:
        Total size in bytes
    """
    try:
        total_size = 0
        
        for item in directory.rglob("*"):
            if item.is_file():
                total_size += item.stat().st_size
        
        return total_size
        
    except Exception as e:
        logger.error(f"❌ Failed to calculate directory size: {e}")
        return 0


async def get_storage_stats() -> Dict:
    """
    Get storage statistics for all directories.
    
    Returns:
        Dictionary with storage statistics
    """
    try:
        stats = {
            "uploads": {
                "path": str(settings.UPLOAD_DIR),
                "size_bytes": await get_directory_size(settings.UPLOAD_DIR),
                "file_count": len(list(settings.UPLOAD_DIR.rglob("*")))
            },
            "processed": {
                "path": str(settings.PROCESSED_DIR),
                "size_bytes": await get_directory_size(settings.PROCESSED_DIR),
                "file_count": len(list(settings.PROCESSED_DIR.rglob("*")))
            },
            "jobs": {
                "path": str(settings.JOBS_DIR),
                "size_bytes": await get_directory_size(settings.JOBS_DIR),
                "file_count": len(list(settings.JOBS_DIR.glob("*.json")))
            }
        }
        
        # Calculate totals
        total_size = sum(s["size_bytes"] for s in stats.values())
        total_files = sum(s["file_count"] for s in stats.values())
        
        stats["total"] = {
            "size_bytes": total_size,
            "size_mb": round(total_size / (1024 * 1024), 2),
            "file_count": total_files
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"❌ Failed to get storage stats: {e}")
        return {"error": str(e)}


# ============================================================================
# HASH UTILITIES
# ============================================================================

def calculate_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
    """
    Calculate hash of file.
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (sha256, sha1, md5)
    
    Returns:
        Hex string of file hash
    """
    import hashlib
    
    try:
        hash_func = hashlib.new(algorithm)
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
        
    except Exception as e:
        logger.error(f"❌ Failed to calculate hash: {e}")
        return ""