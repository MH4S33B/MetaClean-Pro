"""
MetaClean Pro - Utilities Package

Contains utility functions and helpers for file handling, logging, and security.

Modules:
- logger: Structured logging setup
- file_handler: File validation, storage, and cleanup
- security: Authentication and token management
- report: Verification report generation
"""

from .logger import setup_logging, get_logger
from .file_handler import (
    validate_file,
    sanitize_filename,
    save_upload_file,
    create_job_metadata,
    get_job_metadata,
    update_job_metadata,
    delete_job,
    cleanup_old_files
)
from .report import generate_verification_report

__all__ = [
    # Logging
    "setup_logging",
    "get_logger",
    
    # File handling
    "validate_file",
    "sanitize_filename",
    "save_upload_file",
    "create_job_metadata",
    "get_job_metadata",
    "update_job_metadata",
    "delete_job",
    "cleanup_old_files",
    
    # Reports
    "generate_verification_report"
]

# Version info
__version__ = "1.0.0"