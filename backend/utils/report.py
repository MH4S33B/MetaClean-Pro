"""
MetaClean Pro - Report Generation

Generates verification reports showing before/after metadata comparison.

Report Formats:
- JSON: Structured data for API consumption
- TXT: Human-readable text report
- PDF: Professional formatted report (future enhancement)

Report Sections:
- File information
- Metadata before scrubbing
- Metadata after scrubbing
- Removal confirmation
- Risk assessment
- File hash comparison (optional)
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import json

from config import settings
from .logger import get_logger
from .file_handler import calculate_file_hash

logger = get_logger(__name__)


# ============================================================================
# MAIN REPORT GENERATION
# ============================================================================

async def generate_verification_report(
    job_data: Dict,
    format: str = "json"
) -> Dict | str:
    """
    Generate verification report for scrubbed files.
    
    Args:
        job_data: Complete job data with analysis and scrub results
        format: Report format (json, txt, pdf)
    
    Returns:
        Report in requested format
    """
    try:
        logger.info(f"📋 Generating {format.upper()} verification report")
        
        if format == "json":
            return await _generate_json_report(job_data)
        elif format == "txt":
            return await _generate_text_report(job_data)
        elif format == "pdf":
            return await _generate_pdf_report(job_data)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
    except Exception as e:
        logger.error(f"❌ Report generation failed: {e}", exc_info=True)
        raise


# ============================================================================
# JSON REPORT
# ============================================================================

async def _generate_json_report(job_data: Dict) -> Dict:
    """Generate structured JSON report."""
    
    report = {
        "report_metadata": {
            "generated_at": datetime.utcnow().isoformat(),
            "report_type": "MetaClean Pro Verification Report",
            "version": "1.0.0",
            "job_id": job_data.get("job_id")
        },
        "summary": {
            "total_files": job_data.get("file_count", 0),
            "files_analyzed": len(job_data.get("analysis_results", [])),
            "files_scrubbed": len(job_data.get("scrub_results", [])),
            "overall_risk_before": job_data.get("overall_risk", {}),
            "processing_time": _calculate_processing_time(job_data)
        },
        "files": []
    }
    
    # Process each file
    analysis_results = job_data.get("analysis_results", [])
    scrub_results = job_data.get("scrub_results", [])
    
    for i, analysis in enumerate(analysis_results):
        scrub = scrub_results[i] if i < len(scrub_results) else {}
        
        file_report = {
            "file_name": analysis.get("original_name"),
            "file_category": analysis.get("category"),
            "before_scrubbing": {
                "metadata_categories": len(analysis.get("metadata", {})),
                "metadata_fields": list(analysis.get("metadata", {}).keys()),
                "risk_score": analysis.get("risk_assessment", {}).get("score", 0),
                "risk_level": analysis.get("risk_assessment", {}).get("level", "UNKNOWN"),
                "privacy_leaks": analysis.get("privacy_leaks", {}),
                "threats_detected": analysis.get("threats", {})
            },
            "after_scrubbing": {
                "metadata_removed": scrub.get("metadata_removed", []),
                "removal_count": len(scrub.get("metadata_removed", [])),
                "size_reduction_bytes": scrub.get("size_reduction", 0),
                "size_reduction_percent": scrub.get("size_reduction_percent", 0),
                "verification": scrub.get("verification", {}),
                "status": scrub.get("status", "unknown")
            },
            "comparison": {
                "fields_before": len(analysis.get("metadata", {})),
                "fields_after": 0,  # Cleaned
                "fields_removed": len(scrub.get("metadata_removed", [])),
                "successful": scrub.get("status") == "success",
                "verified_clean": scrub.get("verification", {}).get("verified", False)
            }
        }
        
        # Add file hashes if enabled
        if settings.INCLUDE_FILE_HASHES:
            file_report["hashes"] = await _generate_file_hashes(analysis, scrub)
        
        report["files"].append(file_report)
    
    # Add statistics
    report["statistics"] = _calculate_statistics(report["files"])
    
    # Add recommendations
    report["recommendations"] = _generate_recommendations(report)
    
    return report


# ============================================================================
# TEXT REPORT
# ============================================================================

async def _generate_text_report(job_data: Dict) -> str:
    """Generate professional human-readable text report."""
    
    lines = []
    width = 80
    
    def add_sep(char="="): lines.append(char * width)
    def add_header(text): 
        lines.append("")
        add_sep("-")
        lines.append(f" {text} ".center(width, " "))
        add_sep("-")

    # Header
    add_sep("=")
    lines.append(" M E T A C L E A N   P R O ".center(width))
    lines.append(" Advanced Privacy Verification Report ".center(width))
    add_sep("=")
    lines.append(f" Generated At: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append(f" Job ID:       {job_data.get('job_id')}")
    lines.append(f" Version:      1.0.0 (Pro Edition)")
    add_sep("=")

    # Summary
    add_header("EXECUTIVE SUMMARY")
    lines.append(f" Total Files Processed:     {job_data.get('file_count', 0)}")
    lines.append(f" Successfully Sanitized:   {len([r for r in job_data.get('scrub_results', []) if r.get('status') == 'success'])}")
    
    privacy = job_data.get("overall_privacy", {})
    lines.append(f" Batch Privacy Health:      {privacy.get('level', 'UNKNOWN')} ({privacy.get('score', 0)}/100)")
    
    risk = job_data.get("overall_risk", {})
    lines.append(f" Initial Threat Level:      {risk.get('level', 'UNKNOWN')} ({risk.get('score', 0)}/100)")
    lines.append(f" Total Size Reduction:      {job_data.get('scrub_statistics', {}).get('total_size_reduction_bytes', 0):,} bytes")
    lines.append(f" Processing Time:           {_calculate_processing_time(job_data)}")

    # Individual files
    add_header("DETAILED FILE ANALYSIS")
    
    analysis_results = job_data.get("analysis_results", [])
    scrub_results = job_data.get("scrub_results", [])
    
    for i, analysis in enumerate(analysis_results):
        scrub = scrub_results[i] if i < len(scrub_results) else {}
        
        lines.append(f"\n [{i+1}] FILE: {analysis.get('original_name')}")
        lines.append(f" ------------------------------------------------------------------------------")
        lines.append(f"  Category:       {analysis.get('category', 'unknown').upper()}")
        lines.append(f"  Initial Size:   {analysis.get('size', 0):,} bytes")
        
        # Privacy Score
        p_health = analysis.get("privacy_health", {})
        lines.append(f"  Privacy Health: {p_health.get('level', 'UNKNOWN')} ({p_health.get('score', 0)}/100)")
        
        # Leaks
        lines.append(f"\n  DETECTION RESULTS:")
        metadata = analysis.get("metadata", {})
        lines.append(f"   • Metadata Footprint: {len(metadata)} categories found")
        
        concerns = analysis.get("risk_assessment", {}).get("concerns", [])
        if concerns:
            for concern in concerns:
                lines.append(f"   [!] {concern}")
        
        # Scrubbing Result
        lines.append(f"\n  SANITIZATION STATUS: {scrub.get('status', 'unknown').upper()}")
        if scrub.get("status") == "success":
            lines.append(f"   • Fields Removed:     {len(scrub.get('metadata_removed', []))}")
            lines.append(f"   • Final Size:         {scrub.get('clean_size', 0):,} bytes")
            lines.append(f"   • Reduction:          {scrub.get('size_reduction_percent', 0):.2f}%")
            lines.append(f"   • Verification:       {'PASSED (Clean)' if scrub.get('verification', {}).get('verified') else 'WARNING (Some data remains)'}")
            
            removed = scrub.get("metadata_removed", [])
            if removed:
                lines.append(f"   • Removed Categories: {', '.join(removed[:8])}{'...' if len(removed) > 8 else ''}")
        else:
            lines.append(f"   [ERROR] {scrub.get('error', 'Unknown error during processing')}")
        
        lines.append(f" ------------------------------------------------------------------------------")

    # Recommendations
    add_header("SECURITY RECOMMENDATIONS")
    lines.append(" • VERIFICATION: Always manually verify scrubbed files before public distribution.")
    lines.append(" • ORIGINALS: Your original files were NOT modified. Store them in a secure vault.")
    lines.append(" • PREVENTION: Consider disabling GPS/Location services in your camera settings.")
    lines.append(" • COMPLIANCE: Use this report as an audit trail for data privacy compliance.")
    
    # Footer
    lines.append("")
    add_sep("=")
    lines.append(" END OF REPORT ".center(width))
    lines.append(" MetaClean Pro - Zero Telemetry Local Sanitization ".center(width))
    add_sep("=")
    
    return "\n".join(lines)


# ============================================================================
# PDF REPORT
# ============================================================================

async def _generate_pdf_report(job_data: Dict) -> str:
    """
    Generate PDF report.
    
    Note: This is a placeholder. Full PDF generation requires reportlab.
    """
    # For now, return a message that PDF is not implemented
    return "PDF report generation not yet implemented. Please use JSON or TXT format."


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _calculate_processing_time(job_data: Dict) -> str:
    """Calculate total processing time."""
    try:
        started = job_data.get("batch_started_at") or job_data.get("created_at")
        completed = job_data.get("scrub_batch_completed_at") or job_data.get("scrubbing_completed_at")
        
        if started and completed:
            start = datetime.fromisoformat(started)
            end = datetime.fromisoformat(completed)
            duration = (end - start).total_seconds()
            
            if duration < 60:
                return f"{duration:.2f} seconds"
            elif duration < 3600:
                return f"{duration / 60:.2f} minutes"
            else:
                return f"{duration / 3600:.2f} hours"
        
        return "Unknown"
    except:
        return "Unknown"


def _calculate_statistics(files: List[Dict]) -> Dict:
    """Calculate aggregate statistics."""
    stats = {
        "total_files": len(files),
        "successful": 0,
        "failed": 0,
        "total_metadata_removed": 0,
        "total_size_reduction_bytes": 0,
        "average_risk_before": 0,
        "high_risk_files": 0
    }
    
    risk_scores = []
    
    for file in files:
        if file["after_scrubbing"]["status"] == "success":
            stats["successful"] += 1
        else:
            stats["failed"] += 1
        
        stats["total_metadata_removed"] += file["after_scrubbing"]["removal_count"]
        stats["total_size_reduction_bytes"] += file["after_scrubbing"]["size_reduction_bytes"]
        
        risk_score = file["before_scrubbing"]["risk_score"]
        risk_scores.append(risk_score)
        
        if risk_score >= 50:
            stats["high_risk_files"] += 1
    
    if risk_scores:
        stats["average_risk_before"] = round(sum(risk_scores) / len(risk_scores), 2)
    
    stats["total_size_reduction_mb"] = round(stats["total_size_reduction_bytes"] / (1024 * 1024), 2)
    
    return stats


def _generate_recommendations(report: Dict) -> List[str]:
    """Generate personalized recommendations based on report."""
    recommendations = []
    
    stats = report.get("statistics", {})
    
    # High risk files
    if stats.get("high_risk_files", 0) > 0:
        recommendations.append(
            f"⚠️ {stats['high_risk_files']} files had HIGH or CRITICAL privacy risks. "
            "Always verify these files are properly scrubbed before sharing."
        )
    
    # Failed scrubbing
    if stats.get("failed", 0) > 0:
        recommendations.append(
            f"❌ {stats['failed']} files could not be scrubbed. "
            "These may be encrypted or corrupted. Manual review recommended."
        )
    
    # General recommendations
    recommendations.extend([
        "✅ Store original files securely if they contain important metadata",
        "📸 Disable GPS tagging in camera settings to prevent future location leaks",
        "📄 Review document properties in Office files before sharing",
        "🔍 Use MetaClean Pro regularly as part of your privacy workflow",
        "🔒 Consider additional encryption for highly sensitive files"
    ])
    
    return recommendations


async def _generate_file_hashes(analysis: Dict, scrub: Dict) -> Dict:
    """Generate file hashes for verification."""
    hashes = {}
    
    try:
        # Original file hash
        original_path = Path(analysis.get("file_info", {}).get("saved_path", ""))
        if original_path.exists():
            hashes["original_sha256"] = calculate_file_hash(original_path, "sha256")
        
        # Cleaned file hash
        clean_path = Path(scrub.get("output_path", ""))
        if clean_path.exists():
            hashes["cleaned_sha256"] = calculate_file_hash(clean_path, "sha256")
        
        hashes["files_identical"] = hashes.get("original_sha256") == hashes.get("cleaned_sha256")
        
    except Exception as e:
        logger.debug(f"Could not generate file hashes: {e}")
    
    return hashes


# ============================================================================
# REPORT EXPORT
# ============================================================================

async def save_report_to_file(report: Dict | str, job_id: str, format: str) -> Path:
    """
    Save report to file.
    
    Args:
        report: Report data
        job_id: Job identifier
        format: Report format
    
    Returns:
        Path to saved report file
    """
    try:
        report_file = settings.REPORTS_DIR / f"{job_id}_report.{format}"
        
        if format == "json":
            import aiofiles
            async with aiofiles.open(report_file, 'w') as f:
                await f.write(json.dumps(report, indent=2))
        else:
            import aiofiles
            async with aiofiles.open(report_file, 'w') as f:
                await f.write(report)
        
        logger.info(f"✅ Report saved: {report_file}")
        return report_file
        
    except Exception as e:
        logger.error(f"❌ Failed to save report: {e}")
        raise


async def generate_summary_report(job_ids: List[str]) -> Dict:
    """
    Generate summary report across multiple jobs.
    
    Args:
        job_ids: List of job IDs to summarize
    
    Returns:
        Aggregate summary report
    """
    from .file_handler import get_job_metadata
    
    summary = {
        "generated_at": datetime.utcnow().isoformat(),
        "job_count": len(job_ids),
        "total_files": 0,
        "total_scrubbed": 0,
        "total_metadata_removed": 0,
        "jobs": []
    }
    
    for job_id in job_ids:
        job_data = await get_job_metadata(job_id)
        if job_data:
            job_summary = {
                "job_id": job_id,
                "file_count": job_data.get("file_count", 0),
                "status": job_data.get("status"),
                "created_at": job_data.get("created_at")
            }
            
            summary["jobs"].append(job_summary)
            summary["total_files"] += job_data.get("file_count", 0)
            
            scrub_results = job_data.get("scrub_results", [])
            summary["total_scrubbed"] += len([r for r in scrub_results if r.get("status") == "success"])
    
    return summary


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "generate_verification_report",
    "save_report_to_file",
    "generate_summary_report"
]