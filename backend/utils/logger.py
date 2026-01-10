"""
MetaClean Pro - Logging Utilities

Structured logging setup for the application.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional
from datetime import datetime

from config import settings

# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging():
    """
    Configure application-wide logging.
    
    Sets up console and file handlers with appropriate formatting.
    """
    # Create logs directory
    settings.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.LOG_LEVEL)
    console_formatter = ColoredFormatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if enabled)
    if settings.LOG_FILE_ENABLED:
        log_file = settings.LOGS_DIR / 'metaclean.log'
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=settings.LOG_FILE_MAX_BYTES,
            backupCount=settings.LOG_FILE_BACKUP_COUNT,
            encoding='utf-8'
        )
        file_handler.setLevel(settings.LOG_LEVEL)
        file_formatter = logging.Formatter(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    # Error file handler (separate file for errors)
    error_file = settings.LOGS_DIR / 'errors.log'
    error_handler = RotatingFileHandler(
        error_file,
        maxBytes=settings.LOG_FILE_MAX_BYTES,
        backupCount=settings.LOG_FILE_BACKUP_COUNT,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    error_handler.setFormatter(error_formatter)
    root_logger.addHandler(error_handler)
    
    # Suppress noisy loggers
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    
    # Log startup message
    logger = get_logger(__name__)
    logger.info("=" * 80)
    logger.info(f"📋 Logging initialized - Level: {settings.LOG_LEVEL}")
    logger.info(f"📁 Log directory: {settings.LOGS_DIR}")
    logger.info(f"💾 File logging: {'ENABLED' if settings.LOG_FILE_ENABLED else 'DISABLED'}")
    logger.info("=" * 80)


def get_logger(name: str) -> logging.Logger:
    """
    Get logger instance for a module.
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


# ============================================================================
# COLORED CONSOLE FORMATTER
# ============================================================================

class ColoredFormatter(logging.Formatter):
    """
    Custom formatter that adds colors to console output.
    
    Makes logs easier to read in terminal with color coding by level.
    """
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record with colors.
        
        Args:
            record: Log record to format
        
        Returns:
            Formatted and colored log string
        """
        # Get color for level
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # Format the record
        formatted = super().format(record)
        
        # Add color to level name
        colored_level = f"{color}{record.levelname}{reset}"
        formatted = formatted.replace(record.levelname, colored_level, 1)
        
        return formatted


# ============================================================================
# PERFORMANCE LOGGING
# ============================================================================

class PerformanceLogger:
    """
    Context manager for logging operation performance.
    
    Usage:
        with PerformanceLogger("operation_name"):
            # Your code here
            pass
    """
    
    def __init__(self, operation_name: str, logger: Optional[logging.Logger] = None):
        """
        Initialize performance logger.
        
        Args:
            operation_name: Name of operation being measured
            logger: Logger instance (creates new if not provided)
        """
        self.operation_name = operation_name
        self.logger = logger or get_logger(__name__)
        self.start_time = None
    
    def __enter__(self):
        """Start timing."""
        self.start_time = datetime.now()
        self.logger.debug(f"⏱️  Started: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End timing and log duration."""
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(
                f"✅ Completed: {self.operation_name} "
                f"in {duration:.3f}s"
            )
        else:
            self.logger.error(
                f"❌ Failed: {self.operation_name} "
                f"after {duration:.3f}s - {exc_val}"
            )
        
        return False  # Don't suppress exceptions


# ============================================================================
# AUDIT LOGGER
# ============================================================================

class AuditLogger:
    """
    Specialized logger for audit trail.
    
    Logs security-sensitive operations to separate audit log.
    """
    
    def __init__(self):
        """Initialize audit logger."""
        self.logger = get_logger("audit")
        self.audit_file = settings.LOGS_DIR / "audit.log"
        
        # Separate file handler for audit logs
        if settings.AUDIT_ENABLED:
            audit_handler = RotatingFileHandler(
                self.audit_file,
                maxBytes=settings.LOG_FILE_MAX_BYTES,
                backupCount=settings.LOG_FILE_BACKUP_COUNT,
                encoding='utf-8'
            )
            audit_formatter = logging.Formatter(
                fmt='%(asctime)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            audit_handler.setFormatter(audit_formatter)
            self.logger.addHandler(audit_handler)
            self.logger.setLevel(logging.INFO)
    
    def log_file_upload(self, user_id: str, filename: str, size: int, ip: str):
        """Log file upload event."""
        if settings.AUDIT_ENABLED:
            self.logger.info(
                f"UPLOAD - User: {user_id} - File: {filename} - "
                f"Size: {size} bytes - IP: {ip}"
            )
    
    def log_file_analysis(self, user_id: str, job_id: str, file_count: int):
        """Log file analysis event."""
        if settings.AUDIT_ENABLED:
            self.logger.info(
                f"ANALYZE - User: {user_id} - Job: {job_id} - "
                f"Files: {file_count}"
            )
    
    def log_metadata_scrub(self, user_id: str, job_id: str, file_count: int):
        """Log metadata scrubbing event."""
        if settings.AUDIT_ENABLED:
            self.logger.info(
                f"SCRUB - User: {user_id} - Job: {job_id} - "
                f"Files: {file_count}"
            )
    
    def log_file_download(self, user_id: str, job_id: str, filename: str, ip: str):
        """Log file download event."""
        if settings.AUDIT_ENABLED:
            self.logger.info(
                f"DOWNLOAD - User: {user_id} - Job: {job_id} - "
                f"File: {filename} - IP: {ip}"
            )
    
    def log_authentication(self, user_id: str, success: bool, ip: str):
        """Log authentication attempt."""
        if settings.AUDIT_ENABLED:
            status = "SUCCESS" if success else "FAILURE"
            self.logger.warning(
                f"AUTH_{status} - User: {user_id} - IP: {ip}"
            )
    
    def log_security_event(self, event_type: str, details: str, severity: str = "INFO"):
        """Log security event."""
        if settings.AUDIT_ENABLED:
            level = getattr(logging, severity.upper(), logging.INFO)
            self.logger.log(
                level,
                f"SECURITY - Type: {event_type} - Details: {details}"
            )


# Global audit logger instance
audit_logger = AuditLogger()


# ============================================================================
# LOG ANALYSIS UTILITIES
# ============================================================================

def get_recent_logs(log_file: str = "metaclean.log", lines: int = 100) -> list:
    """
    Get recent log entries.
    
    Args:
        log_file: Log file name
        lines: Number of lines to retrieve
    
    Returns:
        List of recent log lines
    """
    try:
        log_path = settings.LOGS_DIR / log_file
        
        if not log_path.exists():
            return []
        
        with open(log_path, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            return all_lines[-lines:]
    
    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Failed to read log file: {e}")
        return []


def get_error_summary(hours: int = 24) -> dict:
    """
    Get summary of errors from last N hours.
    
    Args:
        hours: Number of hours to look back
    
    Returns:
        Dictionary with error statistics
    """
    try:
        error_log = settings.LOGS_DIR / "errors.log"
        
        if not error_log.exists():
            return {"error_count": 0, "errors": []}
        
        # Read error log
        with open(error_log, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Parse and count errors
        cutoff = datetime.now().timestamp() - (hours * 3600)
        recent_errors = []
        
        for line in lines:
            # Simple timestamp extraction
            if line.strip():
                recent_errors.append(line.strip())
        
        return {
            "error_count": len(recent_errors),
            "errors": recent_errors[-50:]  # Last 50 errors
        }
    
    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Failed to get error summary: {e}")
        return {"error_count": 0, "errors": [], "error": str(e)}


def clear_old_logs(days: int = 30):
    """
    Delete log files older than specified days.
    
    Args:
        days: Age threshold in days
    """
    try:
        logger = get_logger(__name__)
        cutoff = datetime.now().timestamp() - (days * 86400)
        deleted = 0
        
        for log_file in settings.LOGS_DIR.glob("*.log*"):
            if log_file.stat().st_mtime < cutoff:
                log_file.unlink()
                deleted += 1
        
        if deleted > 0:
            logger.info(f"🧹 Deleted {deleted} old log files (older than {days} days)")
    
    except Exception as e:
        logger = get_logger(__name__)
        logger.error(f"Failed to clear old logs: {e}")


# ============================================================================
# STRUCTURED LOGGING (JSON)
# ============================================================================

def log_structured(logger: logging.Logger, level: str, event: str, **kwargs):
    """
    Log structured data in JSON format.
    
    Args:
        logger: Logger instance
        level: Log level (info, warning, error, etc.)
        event: Event name
        **kwargs: Additional structured data
    """
    import json
    
    data = {
        "timestamp": datetime.utcnow().isoformat(),
        "event": event,
        **kwargs
    }
    
    # Log as JSON string
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(json.dumps(data))


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "setup_logging",
    "get_logger",
    "ColoredFormatter",
    "PerformanceLogger",
    "AuditLogger",
    "audit_logger",
    "get_recent_logs",
    "get_error_summary",
    "clear_old_logs",
    "log_structured"
]