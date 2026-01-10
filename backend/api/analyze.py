"""
MetaClean Pro - Metadata Analysis API

Handles comprehensive metadata extraction and threat detection.

Endpoints:
- POST /analyze/{job_id} - Analyze uploaded file(s)
- GET /analyze/{job_id}/results - Get analysis results
- GET /analyze/{job_id}/metadata - Get detailed metadata
- GET /analyze/{job_id}/risks - Get risk assessment

Features:
- EXIF, XMP, IPTC extraction from images
- GPS coordinate detection
- Camera and device information
- PDF metadata (author, creator, dates)
- Office document metadata (revisions, comments, tracked changes)
- Embedded object detection
- Steganography indicators
- Macro detection
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional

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
from utils.security_analysis import calculate_privacy_score

logger = get_logger(__name__)
router = APIRouter()


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def analyze_file(file_info: Dict, job_id: str) -> Dict:
    """
    Analyze a single file and extract all metadata.
    
    Args:
        file_info: File information dictionary
        job_id: Job identifier
    
    Returns:
        Dictionary with extracted metadata and analysis results
    """
    file_path = file_info["saved_path"]
    category = file_info["category"]
    
    try:
        logger.info(f"🔍 Analyzing {category} file: {file_info['original_name']}")
        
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
        
        # Calculate privacy health score
        privacy_health = calculate_privacy_score(metadata, threats)
        
        # Calculate risk score (Legacy)
        risk_score = calculate_risk_score(metadata, threats)
        
        # Build analysis result
        result = {
            "file_id": file_info["file_id"],
            "original_name": file_info["original_name"],
            "category": category,
            "size": file_info["size"],
            "analyzed_at": datetime.utcnow().isoformat(),
            "metadata": metadata,
            "threats": threats,
            "privacy_health": privacy_health,
            "risk_assessment": {
                "score": risk_score,
                "level": get_risk_level(risk_score),
                "concerns": generate_concerns(metadata, threats)
            },
            "privacy_leaks": identify_privacy_leaks(metadata)
        }
        
        logger.info(
            f"✅ Analysis complete: {file_info['original_name']} "
            f"(Risk: {result['risk_assessment']['level']})"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Analysis failed for {file_info['original_name']}: {e}", exc_info=True)
        return {
            "file_id": file_info["file_id"],
            "original_name": file_info["original_name"],
            "error": str(e),
            "analyzed_at": datetime.utcnow().isoformat()
        }


def calculate_risk_score(metadata: Dict, threats: Dict) -> int:
    """
    Calculate privacy risk score (0-100).
    
    Args:
        metadata: Extracted metadata
        threats: Detected threats
    
    Returns:
        Risk score from 0 (no risk) to 100 (critical)
    """
    score = 0
    
    # GPS location data = +30 points
    if metadata.get("gps_coordinates"):
        score += 30
    
    # Device/camera information = +10 points
    if metadata.get("device_info") or metadata.get("camera_info"):
        score += 10
    
    # Software/tool information = +5 points
    if metadata.get("software") or metadata.get("creator_tool"):
        score += 5
    
    # Author/company information = +10 points
    if metadata.get("author") or metadata.get("company"):
        score += 10
    
    # Timestamps (creation, modification) = +5 points
    if metadata.get("timestamps"):
        score += 5
    
    # Revision history = +10 points
    if metadata.get("revisions") or metadata.get("tracked_changes"):
        score += 10
    
    # Comments or annotations = +5 points
    if metadata.get("comments") or metadata.get("annotations"):
        score += 5
    
    # Embedded objects = +15 points
    if threats.get("embedded_objects"):
        score += 15
    
    # Macros detected = +20 points
    if threats.get("macros_detected"):
        score += 20
    
    # Steganography indicators = +25 points
    if threats.get("steganography_indicators"):
        score += 25
    
    # Encrypted content = +15 points
    if threats.get("encrypted_content"):
        score += 15
    
    # Alternative data streams = +10 points
    if threats.get("alternative_streams"):
        score += 10
    
    return min(score, 100)  # Cap at 100


def get_risk_level(score: int) -> str:
    """Convert numeric risk score to level."""
    if score >= 75:
        return "CRITICAL"
    elif score >= 50:
        return "HIGH"
    elif score >= 25:
        return "MEDIUM"
    elif score > 0:
        return "LOW"
    else:
        return "NONE"


def _get_avg_privacy_level(score: float) -> str:
    if score >= 90: return "EXCELLENT"
    if score >= 70: return "GOOD"
    if score >= 40: return "POOR"
    return "CRITICAL"


def generate_concerns(metadata: Dict, threats: Dict) -> List[str]:
    """
    Generate human-readable privacy concerns.
    
    Args:
        metadata: Extracted metadata
        threats: Detected threats
    
    Returns:
        List of concern descriptions
    """
    concerns = []
    
    if metadata.get("gps_coordinates"):
        coords = metadata["gps_coordinates"]
        concerns.append(
            f"📍 GPS location embedded: {coords.get('latitude')}, {coords.get('longitude')} "
            f"(reveals exact location where photo was taken)"
        )
    
    if metadata.get("device_info"):
        device = metadata["device_info"]
        concerns.append(
            f"📱 Device information: {device.get('make')} {device.get('model')} "
            f"(can be used for device fingerprinting)"
        )
    
    if metadata.get("author"):
        concerns.append(
            f"✍️ Author name embedded: {metadata['author']} "
            f"(personally identifiable information)"
        )
    
    if metadata.get("company"):
        concerns.append(
            f"🏢 Company/organization: {metadata['company']} "
            f"(reveals institutional affiliation)"
        )
    
    if metadata.get("revisions"):
        rev_count = len(metadata["revisions"])
        concerns.append(
            f"📝 Revision history present: {rev_count} versions tracked "
            f"(exposes document editing history)"
        )
    
    if metadata.get("comments"):
        comment_count = len(metadata["comments"])
        concerns.append(
            f"💬 Hidden comments found: {comment_count} comments "
            f"(may contain sensitive information)"
        )
    
    if threats.get("macros_detected"):
        concerns.append(
            "⚠️ Macros detected: Document contains executable code "
            "(potential security risk)"
        )
    
    if threats.get("embedded_objects"):
        obj_count = len(threats["embedded_objects"])
        concerns.append(
            f"📦 Embedded objects: {obj_count} embedded files/objects found "
            f"(hidden content that may contain malware)"
        )
    
    if threats.get("steganography_indicators"):
        concerns.append(
            "🔍 Steganography indicators: Anomalies suggest hidden data "
            "(file may contain concealed information)"
        )
    
    if threats.get("encrypted_content"):
        concerns.append(
            "🔒 Encrypted content: Document is password-protected "
            "(cannot fully analyze or scrub metadata)"
        )
    
    return concerns


def identify_privacy_leaks(metadata: Dict) -> Dict:
    """
    Identify specific privacy leak categories.
    
    Args:
        metadata: Extracted metadata
    
    Returns:
        Dictionary categorizing privacy leaks
    """
    leaks = {
        "location": False,
        "identity": False,
        "device": False,
        "timestamps": False,
        "institutional": False,
        "sensitive_content": False
    }
    
    # Location leaks
    if metadata.get("gps_coordinates"):
        leaks["location"] = True
    
    # Identity leaks
    if metadata.get("author") or metadata.get("creator"):
        leaks["identity"] = True
    
    # Device leaks
    if metadata.get("device_info") or metadata.get("camera_info"):
        leaks["device"] = True
    
    # Timestamp leaks
    if metadata.get("timestamps"):
        leaks["timestamps"] = True
    
    # Institutional leaks
    if metadata.get("company") or metadata.get("organization"):
        leaks["institutional"] = True
    
    # Sensitive content
    if metadata.get("comments") or metadata.get("tracked_changes"):
        leaks["sensitive_content"] = True
    
    return leaks


# ============================================================================
# ANALYSIS ENDPOINTS
# ============================================================================

@router.post("/analyze/{job_id}")
async def analyze_job(job_id: str, background_tasks: BackgroundTasks, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Start metadata analysis for uploaded file(s).
    
    Args:
        job_id: Job identifier from upload
        background_tasks: FastAPI background tasks
    
    Returns:
        JSON with analysis status and job info
    
    Raises:
        404: Job not found
        400: Job already analyzed or invalid status
    """
    try:
        logger.info(f"🔍 Starting analysis for job: {job_id}")
        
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
        if job_data.get("status") not in ["uploaded", "analyzed"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": f"Invalid job status: {job_data.get('status')}",
                    "expected": "uploaded"
                }
            )
        
        # Update status to analyzing
        job_data["status"] = "analyzing"
        job_data["analysis_started_at"] = datetime.utcnow().isoformat()
        await update_job_metadata(job_id, job_data)
        
        # Analyze all files
        files = job_data.get("files", [])
        analysis_results = []
        
        for file_info in files:
            result = await analyze_file(file_info, job_id)
            analysis_results.append(result)
        
        # Update job with analysis results
        job_data["status"] = "analyzed"
        job_data["analysis_completed_at"] = datetime.utcnow().isoformat()
        job_data["analysis_results"] = analysis_results
        
        # Calculate overall risk
        risk_scores = [r.get("risk_assessment", {}).get("score", 0) for r in analysis_results if "error" not in r]
        overall_risk = max(risk_scores) if risk_scores else 0
        
        # Calculate overall privacy score (average)
        privacy_scores = [r.get("privacy_health", {}).get("score", 100) for r in analysis_results if "error" not in r]
        avg_privacy = sum(privacy_scores) / len(privacy_scores) if privacy_scores else 100
        
        job_data["overall_risk"] = {
            "score": overall_risk,
            "level": get_risk_level(overall_risk)
        }
        
        job_data["overall_privacy"] = {
            "score": round(avg_privacy),
            "level": _get_avg_privacy_level(avg_privacy)
        }
        
        await update_job_metadata(job_id, job_data)
        
        logger.info(
            f"✅ Analysis complete for job: {job_id} "
            f"(Risk: {job_data['overall_risk']['level']})"
        )
        
        return {
            "success": True,
            "message": "Analysis completed",
            "job_id": job_id,
            "files_analyzed": len(analysis_results),
            "overall_risk": job_data["overall_risk"],
            "results_url": f"/api/analyze/{job_id}/results"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Analysis error for job {job_id}: {e}", exc_info=True)
        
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
                "error": "Analysis failed",
                "message": str(e)
            }
        )


@router.get("/analyze/{job_id}/results")
async def get_analysis_results(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get analysis results for a job.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON with complete analysis results
    
    Raises:
        404: Job not found
        400: Analysis not yet completed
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
        
        if job_data.get("status") not in ["analyzed", "scrubbed"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "Analysis not completed",
                    "current_status": job_data.get("status"),
                    "message": "Please run analysis first: POST /api/analyze/{job_id}"
                }
            )
        
        analysis_results = job_data.get("analysis_results", [])
        
        return {
            "success": True,
            "job_id": job_id,
            "analyzed_at": job_data.get("analysis_completed_at"),
            "file_count": len(analysis_results),
            "overall_risk": job_data.get("overall_risk"),
            "overall_privacy": job_data.get("overall_privacy"),
            "results": analysis_results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving results: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to retrieve analysis results"
            }
        )


@router.get("/analyze/{job_id}/metadata")
async def get_detailed_metadata(job_id: str, file_index: int = 0, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get detailed metadata for a specific file.
    
    Args:
        job_id: Job identifier
        file_index: Index of file in batch (default 0)
    
    Returns:
        JSON with detailed metadata breakdown
    
    Raises:
        404: Job or file not found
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
        
        if file_index >= len(analysis_results):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "File index out of range",
                    "file_index": file_index,
                    "total_files": len(analysis_results)
                }
            )
        
        file_result = analysis_results[file_index]
        
        return {
            "success": True,
            "job_id": job_id,
            "file_index": file_index,
            "file_name": file_result.get("original_name"),
            "metadata": file_result.get("metadata", {}),
            "privacy_leaks": file_result.get("privacy_leaks", {})
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving metadata: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to retrieve metadata"
            }
        )


@router.get("/analyze/{job_id}/risks")
async def get_risk_assessment(job_id: str, session: Optional[Dict] = Depends(optional_auth_dependency)):
    """
    Get comprehensive risk assessment for job.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JSON with risk assessment and recommendations
    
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
                    "error": "Job not found"
                }
            )
        
        analysis_results = job_data.get("analysis_results", [])
        
        # Aggregate all concerns
        all_concerns = []
        for result in analysis_results:
            if "error" not in result:
                concerns = result.get("risk_assessment", {}).get("concerns", [])
                all_concerns.extend(concerns)
        
        return {
            "success": True,
            "job_id": job_id,
            "overall_risk": job_data.get("overall_risk"),
            "file_count": len(analysis_results),
            "concerns": all_concerns,
            "recommendations": [
                "🧹 Use the scrubbing feature to remove all identified metadata",
                "🔍 Review privacy leaks before sharing files publicly",
                "⚠️ Pay special attention to HIGH and CRITICAL risk items",
                "📱 Disable GPS tagging in camera settings for future photos",
                "✅ Always verify scrubbed files before distribution"
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error retrieving risk assessment: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": "Failed to retrieve risk assessment"
            }
        )