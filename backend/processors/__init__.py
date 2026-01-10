"""
MetaClean Pro - Processors Package

Contains metadata extraction and scrubbing processors for different file types.

Processors:
- ImageProcessor: Handles JPEG, PNG, TIFF images (EXIF, XMP, IPTC)
- PDFProcessor: Handles PDF documents
- OfficeProcessor: Handles DOCX, XLSX, PPTX files
- ThreatDetector: Detects potential security threats

Each processor implements:
- extract_metadata(): Extract all metadata from file
- scrub_metadata(output_path): Remove metadata and save clean copy
"""

from .base import BaseProcessor
from .image import ImageProcessor
from .pdf import PDFProcessor
from .office import OfficeProcessor
from .detector import ThreatDetector

__all__ = [
    "BaseProcessor",
    "ImageProcessor",
    "PDFProcessor",
    "OfficeProcessor",
    "ThreatDetector"
]

# Version info
__version__ = "1.0.0"