"""
MetaClean Pro - Configuration Module

Centralized configuration management for the application.
Uses environment variables with secure defaults.

Security principles:
- No hardcoded secrets
- Secure defaults for production
- Configurable via environment variables
- File size and type restrictions
"""

import os
from pathlib import Path
from typing import List


class Settings:
    """
    Application settings with environment variable support.
    All settings can be overridden via environment variables.
    """
    
    # ============================================================================
    # APPLICATION INFO
    # ============================================================================
    
    APP_NAME: str = "MetaClean Pro"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "Privacy-focused metadata scrubber and analyzer"
    
    # ============================================================================
    # ENVIRONMENT
    # ============================================================================
    
    # Debug mode - NEVER enable in production
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # Environment type
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Server binding
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # ============================================================================
    # DIRECTORIES (File-based storage)
    # ============================================================================
    
    # Base directory for all storage
    BASE_DIR: Path = Path(__file__).parent
    STORAGE_DIR: Path = BASE_DIR / "storage"
    
    # Upload directory for temporary file storage
    UPLOAD_DIR: Path = STORAGE_DIR / "uploads"
    
    # Processed files directory (sanitized outputs)
    PROCESSED_DIR: Path = STORAGE_DIR / "processed"
    
    # Job metadata directory (JSON files for job tracking)
    JOBS_DIR: Path = STORAGE_DIR / "jobs"
    
    # Session storage (if authentication is enabled)
    SESSIONS_DIR: Path = STORAGE_DIR / "sessions"
    
    # Reports directory (verification reports)
    REPORTS_DIR: Path = STORAGE_DIR / "reports"
    
    # Logs directory
    LOGS_DIR: Path = STORAGE_DIR / "logs"
    
    # ============================================================================
    # FILE HANDLING
    # ============================================================================
    
    # Maximum file size in megabytes
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    
    # Maximum batch size (number of files)
    MAX_BATCH_SIZE: int = int(os.getenv("MAX_BATCH_SIZE", "100"))
    
    # Automatic cleanup time (hours)
    CLEANUP_HOURS: int = int(os.getenv("CLEANUP_HOURS", "1"))
    
    # Supported file extensions by category
    SUPPORTED_IMAGE_FORMATS: List[str] = [
        ".jpg", ".jpeg", ".png", ".tiff", ".tif"
    ]
    
    SUPPORTED_PDF_FORMATS: List[str] = [
        ".pdf"
    ]
    
    SUPPORTED_OFFICE_FORMATS: List[str] = [
        ".docx", ".xlsx", ".pptx"
    ]
    
    # All supported formats combined
    SUPPORTED_FORMATS: List[str] = (
        SUPPORTED_IMAGE_FORMATS + 
        SUPPORTED_PDF_FORMATS + 
        SUPPORTED_OFFICE_FORMATS
    )
    
    # MIME type mapping for validation
    MIME_TYPES: dict = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".tiff": "image/tiff",
        ".tif": "image/tiff",
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }
    
    # ============================================================================
    # SECURITY
    # ============================================================================
    
    # Authentication toggle
    ENABLE_AUTH: bool = os.getenv("ENABLE_AUTH", "False").lower() == "true"
    
    # Secret key for token generation (change in production!)
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", 
        "CHANGE_THIS_IN_PRODUCTION_USE_RANDOM_64_CHAR_STRING"
    )
    
    # Token expiration (hours)
    TOKEN_EXPIRE_HOURS: int = int(os.getenv("TOKEN_EXPIRE_HOURS", "24"))
    
    # Simple password for optional auth (use proper auth in production)
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin123")  # TODO: Change this default password in production!
    
    # Rate limiting
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "True").lower() == "true"
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "3600"))  # seconds
    
    # ============================================================================
    # CORS AND HOSTS
    # ============================================================================
    
    # Allowed CORS origins
    ALLOWED_ORIGINS: List[str] = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:8000,http://localhost:3000,http://127.0.0.1:8000"
    ).split(",")
    
    # Allowed hosts for production
    ALLOWED_HOSTS: List[str] = os.getenv(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1"
    ).split(",")
    
    # ============================================================================
    # LOGGING
    # ============================================================================
    
    # Log level
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO" if not DEBUG else "DEBUG")
    
    # Log format
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Log file settings
    LOG_FILE_ENABLED: bool = os.getenv("LOG_FILE_ENABLED", "True").lower() == "true"
    LOG_FILE_MAX_BYTES: int = 10 * 1024 * 1024  # 10MB
    LOG_FILE_BACKUP_COUNT: int = 5
    
    # Audit logging
    AUDIT_ENABLED: bool = os.getenv("AUDIT_ENABLED", "True").lower() == "true"
    
    # ============================================================================
    # METADATA PROCESSING
    # ============================================================================
    
    # Image quality for scrubbed output (1-100, higher = better quality)
    IMAGE_OUTPUT_QUALITY: int = int(os.getenv("IMAGE_OUTPUT_QUALITY", "95"))
    
    # Preserve image dimensions after scrubbing
    PRESERVE_IMAGE_DIMENSIONS: bool = True
    
    # Add watermark to scrubbed files (optional)
    ADD_WATERMARK: bool = os.getenv("ADD_WATERMARK", "False").lower() == "true"
    WATERMARK_TEXT: str = "Cleaned by MetaClean Pro"
    
    # ============================================================================
    # THREAT DETECTION
    # ============================================================================
    
    # Enable advanced threat detection
    THREAT_DETECTION_ENABLED: bool = True
    
    # Steganography detection threshold (0-100)
    STEGO_DETECTION_THRESHOLD: int = 70
    
    # Warn on suspicious file patterns
    WARN_ON_SUSPICIOUS_PATTERNS: bool = True
    
    # Detected threats that should block processing
    BLOCK_MACRO_FILES: bool = os.getenv("BLOCK_MACRO_FILES", "True").lower() == "true"
    BLOCK_ENCRYPTED_FILES: bool = os.getenv("BLOCK_ENCRYPTED_FILES", "True").lower() == "true"
    BLOCK_EMBEDDED_EXECUTABLES: bool = os.getenv("BLOCK_EMBEDDED_EXECUTABLES", "True").lower() == "true"
    
    # ============================================================================
    # REPORTING
    # ============================================================================
    
    # Report formats supported
    REPORT_FORMATS: List[str] = ["json", "txt", "pdf"]
    
    # Include file hashes in reports
    INCLUDE_FILE_HASHES: bool = True
    
    # Hash algorithm for verification
    HASH_ALGORITHM: str = "sha256"
    
    # Include thumbnail previews in reports (images only)
    INCLUDE_THUMBNAILS: bool = os.getenv("INCLUDE_THUMBNAILS", "True").lower() == "true"
    THUMBNAIL_SIZE: tuple = (200, 200)
    
    # ============================================================================
    # PERFORMANCE
    # ============================================================================
    
    # Enable async processing for batch operations
    ASYNC_PROCESSING: bool = True
    
    # Max concurrent processing tasks
    MAX_CONCURRENT_TASKS: int = int(os.getenv("MAX_CONCURRENT_TASKS", "5"))
    
    # Timeout for single file processing (seconds)
    PROCESSING_TIMEOUT: int = int(os.getenv("PROCESSING_TIMEOUT", "300"))
    
    # ============================================================================
    # PRIVACY & COMPLIANCE
    # ============================================================================
    
    # No telemetry - this should ALWAYS be False
    TELEMETRY_ENABLED: bool = False
    
    # No external network calls - this should ALWAYS be False
    ALLOW_EXTERNAL_REQUESTS: bool = False
    
    # Privacy mode - extra paranoid settings
    PRIVACY_MODE: bool = os.getenv("PRIVACY_MODE", "True").lower() == "true"
    
    # If privacy mode is enabled, zero out file data on delete
    SECURE_DELETE: bool = PRIVACY_MODE
    
    # ============================================================================
    # HELPER METHODS
    # ============================================================================
    
    @classmethod
    def validate_file_extension(cls, filename: str) -> bool:
        """Check if file extension is supported."""
        ext = Path(filename).suffix.lower()
        return ext in cls.SUPPORTED_FORMATS
    
    @classmethod
    def get_file_category(cls, filename: str) -> str:
        """Get file category (image, pdf, office) from filename."""
        ext = Path(filename).suffix.lower()
        
        if ext in cls.SUPPORTED_IMAGE_FORMATS:
            return "image"
        elif ext in cls.SUPPORTED_PDF_FORMATS:
            return "pdf"
        elif ext in cls.SUPPORTED_OFFICE_FORMATS:
            return "office"
        else:
            return "unknown"
    
    @classmethod
    def is_production(cls) -> bool:
        """Check if running in production environment."""
        return cls.ENVIRONMENT.lower() == "production"
    
    @classmethod
    def ensure_directories(cls) -> None:
        """Ensure all required directories exist."""
        directories = [
            cls.STORAGE_DIR,
            cls.UPLOAD_DIR,
            cls.PROCESSED_DIR,
            cls.JOBS_DIR,
            cls.SESSIONS_DIR,
            cls.REPORTS_DIR,
            cls.LOGS_DIR
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_config_summary(cls) -> dict:
        """Get a summary of current configuration (for debugging)."""
        return {
            "app_name": cls.APP_NAME,
            "version": cls.VERSION,
            "environment": cls.ENVIRONMENT,
            "debug": cls.DEBUG,
            "max_file_size_mb": cls.MAX_FILE_SIZE_MB,
            "max_batch_size": cls.MAX_BATCH_SIZE,
            "auth_enabled": cls.ENABLE_AUTH,
            "supported_formats": cls.SUPPORTED_FORMATS,
            "privacy_mode": cls.PRIVACY_MODE,
            "threat_detection": cls.THREAT_DETECTION_ENABLED
        }


# Create global settings instance
settings = Settings()

# Ensure directories exist on import
settings.ensure_directories()


# ============================================================================
# CONFIGURATION VALIDATION
# ============================================================================

def validate_configuration():
    """
    Validate configuration on startup.
    Raises ValueError if critical settings are misconfigured.
    """
    errors = []
    
    # Check for default secret key in production
    if settings.is_production() and settings.SECRET_KEY == "CHANGE_THIS_IN_PRODUCTION_USE_RANDOM_64_CHAR_STRING":
        errors.append("SECRET_KEY must be changed in production!")
    
    # Check for default admin password if auth is enabled
    if settings.ENABLE_AUTH and settings.ADMIN_PASSWORD == "admin123":
        errors.append("ADMIN_PASSWORD must be changed from default value!")
    
    # Verify file size limits are reasonable
    if settings.MAX_FILE_SIZE_MB > 500:
        errors.append("MAX_FILE_SIZE_MB should not exceed 500MB for security")
    
    # Verify batch size is reasonable
    if settings.MAX_BATCH_SIZE > 1000:
        errors.append("MAX_BATCH_SIZE should not exceed 1000 for performance")
    
    # Security checks
    if settings.TELEMETRY_ENABLED:
        errors.append("TELEMETRY_ENABLED must be False for privacy compliance")
    
    if settings.ALLOW_EXTERNAL_REQUESTS:
        errors.append("ALLOW_EXTERNAL_REQUESTS must be False for security")
    
    if errors:
        error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValueError(error_msg)


# Validate on import
if settings.is_production():
    validate_configuration()