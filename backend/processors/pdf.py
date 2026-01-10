"""
MetaClean Pro - PDF Processor

Handles metadata extraction and scrubbing for PDF documents.

Metadata types extracted:
- Document info: Title, author, subject, keywords
- Creator/producer software
- Creation and modification dates
- PDF version
- Page count
- Encryption status
- Forms and annotations
- JavaScript
- Embedded files

Security concerns detected:
- Password protection
- Embedded scripts
- Form data
- Annotations with personal info
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import re

from PyPDF2 import PdfReader, PdfWriter

from .base import BaseProcessor
from utils.logger import get_logger

logger = get_logger(__name__)


class PDFProcessor(BaseProcessor):
    """
    Processor for PDF documents.
    
    Extracts and removes document metadata, properties, and embedded data.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize PDF processor.
        
        Args:
            file_path: Path to PDF file
        """
        super().__init__(file_path)
        self._reader = None
    
    def _load_pdf(self) -> PdfReader:
        """
        Load PDF using PyPDF2.
        
        Returns:
            PdfReader object
        """
        if self._reader is None:
            try:
                self._reader = PdfReader(str(self.file_path))
                logger.debug(f"Loaded PDF: {self.file_name} ({len(self._reader.pages)} pages)")
            except Exception as e:
                logger.error(f"Failed to load PDF: {e}")
                raise
        
        return self._reader
    
    async def extract_metadata(self) -> Dict:
        """
        Extract all metadata from PDF.
        
        Returns:
            Dictionary with all extracted metadata
        """
        try:
            logger.info(f"📄 Extracting metadata from PDF: {self.file_name}")
            
            reader = self._load_pdf()
            
            metadata = {
                "file_info": self.get_file_info(),
                "document_info": self._extract_document_info(reader),
                "pdf_properties": self._extract_pdf_properties(reader),
                "author": None,
                "creator": None,
                "producer": None,
                "timestamps": {},
                "security": self._extract_security_info(reader),
                "content_analysis": self._analyze_content(reader)
            }
            
            # Extract specific fields from document info
            if metadata["document_info"]:
                doc_info = metadata["document_info"]
                metadata["author"] = doc_info.get("Author")
                metadata["creator"] = doc_info.get("Creator")
                metadata["producer"] = doc_info.get("Producer")
                metadata["timestamps"] = {
                    "creation_date": doc_info.get("CreationDate"),
                    "modification_date": doc_info.get("ModDate")
                }
            
            # Remove None values
            metadata = {k: v for k, v in metadata.items() if v is not None and v != {}}
            
            logger.info(f"✅ Extracted {len(metadata)} metadata categories")
            
            return metadata
            
        except Exception as e:
            logger.error(f"❌ Failed to extract PDF metadata: {e}", exc_info=True)
            return {"error": str(e)}
    
    def _extract_document_info(self, reader: PdfReader) -> Optional[Dict]:
        """
        Extract document information dictionary.
        
        Args:
            reader: PdfReader object
        
        Returns:
            Document info dictionary
        """
        try:
            doc_info = {}
            
            if reader.metadata:
                # Standard metadata fields
                metadata_fields = [
                    "title", "author", "subject", "creator",
                    "producer", "keywords", "creation_date", "mod_date"
                ]
                
                for field in metadata_fields:
                    # Try both lowercase and capitalized versions
                    value = getattr(reader.metadata, field, None)
                    if value:
                        # Capitalize field name for consistency
                        field_name = field.replace("_", " ").title().replace(" ", "")
                        doc_info[field_name] = str(value)
                
                # Handle date fields specially
                if hasattr(reader.metadata, 'creation_date') and reader.metadata.creation_date:
                    doc_info["CreationDate"] = self._format_pdf_date(reader.metadata.creation_date)
                
                if hasattr(reader.metadata, 'modification_date') and reader.metadata.modification_date:
                    doc_info["ModDate"] = self._format_pdf_date(reader.metadata.modification_date)
            
            if doc_info:
                logger.debug(f"Extracted {len(doc_info)} document info fields")
                return doc_info
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting document info: {e}")
            return None
    
    def _format_pdf_date(self, date_value) -> str:
        """
        Format PDF date to readable string.
        
        Args:
            date_value: PDF date value
        
        Returns:
            Formatted date string
        """
        try:
            if isinstance(date_value, datetime):
                return date_value.isoformat()
            elif isinstance(date_value, str):
                # PDF date format: D:YYYYMMDDHHmmSSOHH'mm'
                if date_value.startswith("D:"):
                    date_str = date_value[2:16]  # Extract YYYYMMDDHHmmSS
                    try:
                        dt = datetime.strptime(date_str, "%Y%m%d%H%M%S")
                        return dt.isoformat()
                    except:
                        return date_value
                return date_value
            else:
                return str(date_value)
        except:
            return str(date_value)
    
    def _extract_pdf_properties(self, reader: PdfReader) -> Dict:
        """
        Extract PDF properties and structure info.
        
        Args:
            reader: PdfReader object
        
        Returns:
            PDF properties dictionary
        """
        properties = {
            "page_count": len(reader.pages),
            "is_encrypted": reader.is_encrypted,
            "pdf_version": None
        }
        
        try:
            # Get PDF version from header
            with open(self.file_path, 'rb') as f:
                header = f.read(10).decode('utf-8', errors='ignore')
                version_match = re.search(r'PDF-(\d+\.\d+)', header)
                if version_match:
                    properties["pdf_version"] = version_match.group(1)
        except Exception as e:
            logger.debug(f"Could not extract PDF version: {e}")
        
        return properties
    
    def _extract_security_info(self, reader: PdfReader) -> Optional[Dict]:
        """
        Extract security and encryption information.
        
        Args:
            reader: PdfReader object
        
        Returns:
            Security info dictionary or None
        """
        security_info = {}
        
        try:
            if reader.is_encrypted:
                security_info["encrypted"] = True
                security_info["warning"] = "Document is encrypted/password-protected"
                logger.warning("⚠️ PDF is encrypted")
            
            # Check for form fields
            if hasattr(reader, 'get_fields') and reader.get_fields():
                security_info["has_forms"] = True
                security_info["form_field_count"] = len(reader.get_fields())
            
            # Check for JavaScript
            if hasattr(reader, 'get_fields'):
                try:
                    # Scan for JavaScript in pages
                    has_javascript = False
                    for page in reader.pages:
                        if '/AA' in page or '/OpenAction' in page:
                            has_javascript = True
                            break
                    
                    if has_javascript:
                        security_info["has_javascript"] = True
                        security_info["warning_javascript"] = "Document may contain JavaScript"
                        logger.warning("⚠️ PDF contains JavaScript")
                except:
                    pass
            
            return security_info if security_info else None
            
        except Exception as e:
            logger.debug(f"Error extracting security info: {e}")
            return None
    
    def _analyze_content(self, reader: PdfReader) -> Dict:
        """
        Analyze PDF content for additional metadata.
        
        Args:
            reader: PdfReader object
        
        Returns:
            Content analysis dictionary
        """
        analysis = {
            "page_count": len(reader.pages)
        }
        
        try:
            # Check for annotations
            annotation_count = 0
            has_comments = False
            
            for page in reader.pages:
                if '/Annots' in page:
                    annots = page['/Annots']
                    if annots:
                        annotation_count += len(annots)
                        has_comments = True
            
            if annotation_count > 0:
                analysis["annotations"] = annotation_count
                analysis["has_comments"] = has_comments
            
            # Check for embedded files
            if hasattr(reader, 'attachments') and reader.attachments:
                analysis["embedded_files"] = len(reader.attachments)
                logger.warning(f"⚠️ PDF contains {len(reader.attachments)} embedded files")
            
            # Estimate text content
            try:
                text_length = 0
                for page in reader.pages[:5]:  # Sample first 5 pages
                    text = page.extract_text()
                    text_length += len(text)
                
                analysis["estimated_text_length"] = text_length
                analysis["appears_scanned"] = text_length < 100  # Very little text = likely scanned
            except:
                pass
            
        except Exception as e:
            logger.debug(f"Error analyzing content: {e}")
        
        return analysis
    
    async def scrub_metadata(self, output_path: str) -> List[str]:
        """
        Remove all metadata from PDF and save clean copy.
        
        Args:
            output_path: Path where clean PDF should be saved
        
        Returns:
            List of metadata fields that were removed
        """
        try:
            logger.info(f"🧹 Scrubbing metadata from PDF: {self.file_name}")
            
            output = self.validate_output_path(output_path)
            
            # Load original PDF
            reader = self._load_pdf()
            
            # Check if encrypted
            if reader.is_encrypted:
                raise ValueError(
                    "Cannot scrub metadata from encrypted PDF. "
                    "Please remove password protection first."
                )
            
            # Extract metadata before removal (for reporting)
            original_metadata = await self.extract_metadata()
            removed_fields = list(original_metadata.keys())
            
            # Create new PDF writer
            writer = PdfWriter()
            
            # Copy all pages without metadata
            for page in reader.pages:
                writer.add_page(page)
            
            # Explicitly remove metadata
            writer.add_metadata({})
            
            # Remove document info
            if hasattr(writer, '_info') and writer._info:
                writer._info = None
            
            # Write clean PDF
            with open(output, 'wb') as output_file:
                writer.write(output_file)
            
            # Verify metadata removal
            try:
                verify_reader = PdfReader(str(output))
                if verify_reader.metadata:
                    remaining = {k: v for k, v in verify_reader.metadata.items() if v}
                    if remaining:
                        logger.warning(f"⚠️ Some metadata may remain: {list(remaining.keys())}")
                    else:
                        logger.info("✅ All metadata successfully removed")
                else:
                    logger.info("✅ All metadata successfully removed")
            except Exception as e:
                logger.debug(f"Could not verify scrubbing: {e}")
            
            logger.info(
                f"✅ Metadata scrubbed: {self.file_name} -> {output.name} "
                f"(Removed {len(removed_fields)} metadata categories)"
            )
            
            return removed_fields
            
        except Exception as e:
            logger.error(f"❌ Failed to scrub PDF metadata: {e}", exc_info=True)
            raise
    
    def get_page_text(self, page_number: int = 0) -> str:
        """
        Extract text from a specific page.
        
        Args:
            page_number: Page index (0-based)
        
        Returns:
            Extracted text
        """
        try:
            reader = self._load_pdf()
            
            if page_number >= len(reader.pages):
                raise ValueError(f"Page {page_number} does not exist")
            
            page = reader.pages[page_number]
            return page.extract_text()
            
        except Exception as e:
            logger.error(f"Error extracting page text: {e}")
            return ""
    
    def is_encrypted(self) -> bool:
        """
        Check if PDF is encrypted/password-protected.
        
        Returns:
            True if encrypted
        """
        try:
            reader = self._load_pdf()
            return reader.is_encrypted
        except:
            return False
    
    def get_outline(self) -> Optional[List]:
        """
        Get PDF outline/bookmarks.
        
        Returns:
            List of outline items or None
        """
        try:
            reader = self._load_pdf()
            if hasattr(reader, 'outline') and reader.outline:
                return reader.outline
            return None
        except:
            return None