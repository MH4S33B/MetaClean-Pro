"""
MetaClean Pro - Base Processor

Abstract base class for all file processors.
Defines the common interface for metadata extraction and scrubbing.

All processors must implement:
- extract_metadata(): Extract metadata from file
- scrub_metadata(output_path): Remove metadata and create clean copy
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional
import hashlib

from utils.logger import get_logger

logger = get_logger(__name__)


class BaseProcessor(ABC):
    """
    Abstract base class for file processors.
    
    Provides common functionality for all file type processors.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize processor with file path.
        
        Args:
            file_path: Path to file to process
        
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        self.file_path = Path(file_path)
        
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        self.file_name = self.file_path.name
        self.file_size = self.file_path.stat().st_size
        self.file_extension = self.file_path.suffix.lower()
        
        logger.debug(f"Initialized processor for: {self.file_name}")
    
    @abstractmethod
    async def extract_metadata(self) -> Dict:
        """
        Extract all metadata from the file.
        
        Returns:
            Dictionary containing all extracted metadata
        
        This method must be implemented by subclasses.
        """
        pass
    
    @abstractmethod
    async def scrub_metadata(self, output_path: str) -> List[str]:
        """
        Remove metadata from file and save clean copy.
        
        Args:
            output_path: Path where clean file should be saved
        
        Returns:
            List of metadata fields that were removed
        
        This method must be implemented by subclasses.
        """
        pass
    
    def get_file_hash(self, algorithm: str = "sha256") -> str:
        """
        Calculate file hash.
        
        Args:
            algorithm: Hash algorithm to use (md5, sha1, sha256)
        
        Returns:
            Hex string of file hash
        """
        hash_func = hashlib.new(algorithm)
        
        with open(self.file_path, 'rb') as f:
            # Read in chunks to handle large files
            for chunk in iter(lambda: f.read(8192), b''):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    def get_file_info(self) -> Dict:
        """
        Get basic file information.
        
        Returns:
            Dictionary with file details
        """
        stat = self.file_path.stat()
        
        return {
            "name": self.file_name,
            "path": str(self.file_path),
            "size": self.file_size,
            "extension": self.file_extension,
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "accessed": stat.st_atime
        }
    
    def validate_output_path(self, output_path: str) -> Path:
        """
        Validate and prepare output path.
        
        Args:
            output_path: Desired output path
        
        Returns:
            Validated Path object
        
        Raises:
            ValueError: If output path is invalid
        """
        output = Path(output_path)
        
        # Create parent directory if it doesn't exist
        output.parent.mkdir(parents=True, exist_ok=True)
        
        # Don't overwrite the original file
        if output.resolve() == self.file_path.resolve():
            raise ValueError("Output path cannot be the same as input file")
        
        return output
    
    def format_metadata_dict(self, metadata: Dict, prefix: str = "") -> Dict:
        """
        Format nested metadata dictionary for display.
        
        Args:
            metadata: Raw metadata dictionary
            prefix: Prefix for nested keys
        
        Returns:
            Flattened metadata dictionary
        """
        formatted = {}
        
        for key, value in metadata.items():
            full_key = f"{prefix}{key}" if prefix else key
            
            if isinstance(value, dict):
                # Recursively flatten nested dicts
                formatted.update(
                    self.format_metadata_dict(value, f"{full_key}.")
                )
            elif isinstance(value, (list, tuple)) and len(value) > 0:
                # Handle lists
                if isinstance(value[0], dict):
                    for i, item in enumerate(value):
                        formatted.update(
                            self.format_metadata_dict(item, f"{full_key}[{i}].")
                        )
                else:
                    formatted[full_key] = value
            else:
                formatted[full_key] = value
        
        return formatted
    
    def is_sensitive_field(self, field_name: str) -> bool:
        """
        Check if metadata field contains sensitive information.
        
        Args:
            field_name: Name of metadata field
        
        Returns:
            True if field is considered sensitive
        """
        sensitive_keywords = [
            "gps", "location", "latitude", "longitude",
            "author", "creator", "owner", "company", "organization",
            "device", "camera", "make", "model", "serial",
            "software", "application", "tool",
            "name", "email", "phone", "address",
            "comment", "description", "subject",
            "revision", "version", "edit"
        ]
        
        field_lower = field_name.lower()
        return any(keyword in field_lower for keyword in sensitive_keywords)
    
    def categorize_metadata(self, metadata: Dict) -> Dict:
        """
        Categorize metadata by type for analysis.
        
        Args:
            metadata: Extracted metadata
        
        Returns:
            Dictionary with categorized metadata
        """
        categories = {
            "location": {},
            "identity": {},
            "device": {},
            "software": {},
            "timestamps": {},
            "content": {},
            "other": {}
        }
        
        for key, value in metadata.items():
            key_lower = key.lower()
            
            if any(k in key_lower for k in ["gps", "location", "latitude", "longitude"]):
                categories["location"][key] = value
            elif any(k in key_lower for k in ["author", "creator", "owner", "company"]):
                categories["identity"][key] = value
            elif any(k in key_lower for k in ["device", "camera", "make", "model"]):
                categories["device"][key] = value
            elif any(k in key_lower for k in ["software", "application", "tool"]):
                categories["software"][key] = value
            elif any(k in key_lower for k in ["date", "time", "created", "modified"]):
                categories["timestamps"][key] = value
            elif any(k in key_lower for k in ["comment", "subject", "description"]):
                categories["content"][key] = value
            else:
                categories["other"][key] = value
        
        # Remove empty categories
        return {k: v for k, v in categories.items() if v}
    
    async def verify_scrubbing(self, original_metadata: Dict, clean_path: str) -> Dict:
        """
        Verify that metadata was successfully removed.
        
        Args:
            original_metadata: Metadata before scrubbing
            clean_path: Path to scrubbed file
        
        Returns:
            Verification results
        """
        try:
            # Create new processor instance for clean file
            clean_processor = self.__class__(clean_path)
            clean_metadata = await clean_processor.extract_metadata()
            
            # Count remaining sensitive fields
            remaining_sensitive = []
            for key, value in clean_metadata.items():
                if self.is_sensitive_field(key) and value:
                    remaining_sensitive.append(key)
            
            original_count = len(original_metadata)
            clean_count = len(clean_metadata)
            removed_count = original_count - clean_count
            
            return {
                "success": len(remaining_sensitive) == 0,
                "original_metadata_count": original_count,
                "remaining_metadata_count": clean_count,
                "removed_count": removed_count,
                "remaining_sensitive_fields": remaining_sensitive,
                "removal_percentage": round((removed_count / original_count * 100), 2) if original_count > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def __repr__(self) -> str:
        """String representation of processor."""
        return f"{self.__class__.__name__}(file='{self.file_name}')"
    
    def __str__(self) -> str:
        """User-friendly string representation."""
        return f"{self.__class__.__name__} for {self.file_name} ({self.file_size} bytes)"