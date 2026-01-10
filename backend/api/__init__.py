"""
MetaClean Pro - Backend Package

A production-grade, privacy-focused metadata scrubber and analyzer.

Features:
- Multi-format support (images, PDFs, Office documents)
- Advanced metadata extraction and removal
- Threat detection (steganography, macros, embedded objects)
- Batch processing with progress tracking
- Zero telemetry, air-gapped processing
- Comprehensive verification reports

Security Principles:
- No external network calls
- Sandboxed file processing
- Automatic cleanup of temporary files
- Input validation and size limits
- No user data logging or tracking

Author: Security Engineering Team
Version: 1.0.0
Python: 3.11+
License: MIT
"""

__version__ = "1.0.0"
__author__ = "Security Engineering Team"
__license__ = "MIT"

# Package metadata
__all__ = [
    "__version__",
    "__author__",
    "__license__",
    "settings",
]

# Import key configuration
# Import key configuration
try:
    from config import settings
except ImportError:
    # Fallback if imported from parent
    from backend.config import settings

# ASCII Art Banner (displayed on import in debug mode)
BANNER = """
╔═══════════════════════════════════════════════════════════════════════════════════╗
║                                                                                   ║
║   ███╗   ███╗███████╗████████╗ █████╗  ██████╗██╗     ███████╗ █████╗ ████   ██╗  ║
║   ████╗ ████║██╔════╝╚══██╔══╝██╔══██╗██╔════╝██║     ██╔════╝██   ██╗██ ██  ██║  ║
║   ██╔████╔██║█████╗     ██║   ███████║██║     ██║     █████╗  ███████║██║ ██ ██║  ║
║   ██║╚██╔╝██║██╔══╝     ██║   ██╔══██║██║     ██║     ██╔══╝  ██╔══██║██║  ████║  ║
║   ██║ ╚═╝ ██║███████╗   ██║   ██║  ██║╚██████╗███████╗███████╗██║  ██║██║   ███║  ║
║   ╚═╝     ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝     ╚╝  ║
║                                                                                   ║
║                             MetaClean Pro - Privacy First                         ║
║                          Metadata Scrubber & Analyzer v1.0.0                      ║
║                                                                                   ║
╚═══════════════════════════════════════════════════════════════════════════════════╝
"""

# Display banner in debug mode
if settings.DEBUG:
    print(BANNER)
    print(f"🔧 Environment: {settings.ENVIRONMENT}")
    print(f"🛡️  Privacy Mode: {'ENABLED' if settings.PRIVACY_MODE else 'DISABLED'}")
    print(f"🔐 Authentication: {'ENABLED' if settings.ENABLE_AUTH else 'DISABLED'}")
    print(f"📁 Storage: {settings.STORAGE_DIR}")
    print("=" * 65)