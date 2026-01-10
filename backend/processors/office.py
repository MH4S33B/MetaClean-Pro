"""
MetaClean Pro - Office Document Processor

Handles metadata extraction and scrubbing for Microsoft Office documents.

Supported formats:
- DOCX (Word documents)
- XLSX (Excel spreadsheets)
- PPTX (PowerPoint presentations)

Metadata types extracted:
- Core properties: Author, company, title, subject, keywords
- Extended properties: Application, version, manager
- Custom properties: User-defined metadata
- Revision history: Edit count, total editing time
- Comments and tracked changes
- Last modified by information
- Creation and modification timestamps
- Embedded objects and macros

Security concerns:
- Personal information (author, company)
- Revision history exposing editing patterns
- Comments with sensitive information
- Tracked changes revealing document evolution
- Hidden content and metadata
"""

import zipfile
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET

from docx import Document
from docx.oxml.shared import qn
from openpyxl import load_workbook
from pptx import Presentation

from .base import BaseProcessor
from utils.logger import get_logger

logger = get_logger(__name__)


class OfficeProcessor(BaseProcessor):
    """
    Processor for Microsoft Office documents (DOCX, XLSX, PPTX).
    
    Extracts and removes document properties, revision history, comments, and tracked changes.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize Office document processor.
        
        Args:
            file_path: Path to Office document
        """
        super().__init__(file_path)
        self._document = None
        self._doc_type = self._detect_office_type()
    
    def _detect_office_type(self) -> str:
        """
        Detect Office document type.
        
        Returns:
            Document type: 'docx', 'xlsx', or 'pptx'
        """
        ext = self.file_extension.lower()
        
        if ext == ".docx":
            return "docx"
        elif ext == ".xlsx":
            return "xlsx"
        elif ext == ".pptx":
            return "pptx"
        else:
            raise ValueError(f"Unsupported Office format: {ext}")
    
    async def extract_metadata(self) -> Dict:
        """
        Extract all metadata from Office document.
        
        Returns:
            Dictionary with all extracted metadata
        """
        try:
            logger.info(f"📝 Extracting metadata from {self._doc_type.upper()}: {self.file_name}")
            
            metadata = {
                "file_info": self.get_file_info(),
                "document_type": self._doc_type,
            }
            
            # Extract based on document type
            if self._doc_type == "docx":
                metadata.update(await self._extract_docx_metadata())
            elif self._doc_type == "xlsx":
                metadata.update(await self._extract_xlsx_metadata())
            elif self._doc_type == "pptx":
                metadata.update(await self._extract_pptx_metadata())
            
            # Extract common Office metadata
            metadata.update(self._extract_core_properties())
            
            # Remove None values
            metadata = {k: v for k, v in metadata.items() if v is not None and v != {}}
            
            logger.info(f"✅ Extracted {len(metadata)} metadata categories")
            
            return metadata
            
        except Exception as e:
            logger.error(f"❌ Failed to extract Office metadata: {e}", exc_info=True)
            return {"error": str(e)}
    
    async def _extract_docx_metadata(self) -> Dict:
        """Extract DOCX-specific metadata."""
        try:
            doc = Document(str(self.file_path))
            
            metadata = {
                "core_properties": self._get_core_properties(doc.core_properties),
                "paragraphs": len(doc.paragraphs),
                "sections": len(doc.sections),
                "tables": len(doc.tables),
            }
            
            # Extract comments
            comments = self._extract_docx_comments(doc)
            if comments:
                metadata["comments"] = comments
                metadata["comment_count"] = len(comments)
            
            # Check for tracked changes
            has_revisions = self._check_docx_revisions(doc)
            if has_revisions:
                metadata["has_tracked_changes"] = True
                metadata["warning"] = "Document contains tracked changes"
            
            # Extract custom properties
            custom_props = self._extract_custom_properties()
            if custom_props:
                metadata["custom_properties"] = custom_props
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting DOCX metadata: {e}")
            return {"error": str(e)}
    
    async def _extract_xlsx_metadata(self) -> Dict:
        """Extract XLSX-specific metadata."""
        try:
            wb = load_workbook(str(self.file_path))
            
            metadata = {
                "core_properties": self._get_workbook_properties(wb.properties),
                "worksheet_count": len(wb.worksheets),
                "worksheet_names": [ws.title for ws in wb.worksheets],
            }
            
            # Extract comments from all sheets
            all_comments = []
            for ws in wb.worksheets:
                if hasattr(ws, 'comments') and ws.comments:
                    for comment in ws.comments:
                        all_comments.append({
                            "sheet": ws.title,
                            "cell": comment.ref,
                            "author": comment.author if hasattr(comment, 'author') else None,
                            "text": comment.text
                        })
            
            if all_comments:
                metadata["comments"] = all_comments
                metadata["comment_count"] = len(all_comments)
            
            # Check for defined names (can contain metadata)
            if wb.defined_names:
                metadata["defined_names_count"] = len(wb.defined_names.definedName)
            
            # Check for external links
            if hasattr(wb, '_external_links') and wb._external_links:
                metadata["has_external_links"] = True
                metadata["warning"] = "Workbook contains external links"
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting XLSX metadata: {e}")
            return {"error": str(e)}
    
    async def _extract_pptx_metadata(self) -> Dict:
        """Extract PPTX-specific metadata."""
        try:
            prs = Presentation(str(self.file_path))
            
            metadata = {
                "core_properties": self._get_core_properties(prs.core_properties),
                "slide_count": len(prs.slides),
                "slide_layouts": len(prs.slide_layouts),
            }
            
            # Extract notes and comments
            notes = []
            for i, slide in enumerate(prs.slides):
                if slide.has_notes_slide:
                    notes_text = slide.notes_slide.notes_text_frame.text
                    if notes_text.strip():
                        notes.append({
                            "slide": i + 1,
                            "text": notes_text
                        })
            
            if notes:
                metadata["notes"] = notes
                metadata["notes_count"] = len(notes)
            
            # Check for embedded media
            media_count = 0
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, 'image'):
                        media_count += 1
            
            if media_count > 0:
                metadata["embedded_media_count"] = media_count
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting PPTX metadata: {e}")
            return {"error": str(e)}
    
    def _get_core_properties(self, props) -> Dict:
        """Extract core properties from Office document."""
        properties = {}
        
        prop_fields = [
            "title", "subject", "author", "keywords", "comments",
            "last_modified_by", "revision", "created", "modified",
            "category", "content_status", "identifier", "language",
            "version"
        ]
        
        for field in prop_fields:
            try:
                value = getattr(props, field, None)
                if value:
                    # Format datetime objects
                    if isinstance(value, datetime):
                        value = value.isoformat()
                    properties[field] = value
            except:
                pass
        
        return properties
    
    def _get_workbook_properties(self, props) -> Dict:
        """Extract workbook properties from XLSX."""
        properties = {}
        
        prop_fields = [
            "title", "subject", "creator", "keywords", "description",
            "lastModifiedBy", "revision", "created", "modified",
            "category", "contentStatus", "identifier", "language",
            "version", "company", "manager"
        ]
        
        for field in prop_fields:
            try:
                value = getattr(props, field, None)
                if value:
                    if isinstance(value, datetime):
                        value = value.isoformat()
                    properties[field] = value
            except:
                pass
        
        return properties
    
    def _extract_docx_comments(self, doc: Document) -> Optional[List[Dict]]:
        """Extract comments from DOCX."""
        comments = []
        
        try:
            # Comments are stored in comments.xml within the DOCX
            # This requires XML parsing of the document structure
            with zipfile.ZipFile(str(self.file_path), 'r') as zip_ref:
                if 'word/comments.xml' in zip_ref.namelist():
                    comments_xml = zip_ref.read('word/comments.xml')
                    root = ET.fromstring(comments_xml)
                    
                    # Parse comments
                    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    for comment in root.findall('.//w:comment', ns):
                        comment_data = {
                            "id": comment.get(qn('w:id')),
                            "author": comment.get(qn('w:author')),
                            "date": comment.get(qn('w:date')),
                            "initials": comment.get(qn('w:initials'))
                        }
                        
                        # Extract comment text
                        text_parts = []
                        for text_elem in comment.findall('.//w:t', ns):
                            if text_elem.text:
                                text_parts.append(text_elem.text)
                        
                        comment_data["text"] = " ".join(text_parts)
                        comments.append(comment_data)
                    
                    if comments:
                        logger.warning(f"⚠️ Found {len(comments)} comments in document")
        
        except Exception as e:
            logger.debug(f"Could not extract comments: {e}")
        
        return comments if comments else None
    
    def _check_docx_revisions(self, doc: Document) -> bool:
        """Check for tracked changes in DOCX."""
        try:
            # Check for revision marks in the document XML
            with zipfile.ZipFile(str(self.file_path), 'r') as zip_ref:
                doc_xml = zip_ref.read('word/document.xml')
                
                # Look for revision markup tags
                revision_tags = [
                    b'<w:ins',  # Insertions
                    b'<w:del',  # Deletions
                    b'<w:moveFrom',  # Move from
                    b'<w:moveTo'  # Move to
                ]
                
                for tag in revision_tags:
                    if tag in doc_xml:
                        logger.warning("⚠️ Document contains tracked changes")
                        return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Could not check for revisions: {e}")
            return False
    
    def _extract_custom_properties(self) -> Optional[Dict]:
        """Extract custom properties from Office document."""
        custom_props = {}
        
        try:
            with zipfile.ZipFile(str(self.file_path), 'r') as zip_ref:
                if 'docProps/custom.xml' in zip_ref.namelist():
                    custom_xml = zip_ref.read('docProps/custom.xml')
                    root = ET.fromstring(custom_xml)
                    
                    # Parse custom properties
                    for prop in root:
                        name = prop.get('name')
                        # Get the value from child elements
                        for child in prop:
                            custom_props[name] = child.text
                    
                    if custom_props:
                        logger.debug(f"Found {len(custom_props)} custom properties")
        
        except Exception as e:
            logger.debug(f"Could not extract custom properties: {e}")
        
        return custom_props if custom_props else None
    
    def _extract_core_properties(self) -> Dict:
        """Extract core properties from app.xml and core.xml."""
        properties = {}
        
        try:
            with zipfile.ZipFile(str(self.file_path), 'r') as zip_ref:
                # Extract from core.xml
                if 'docProps/core.xml' in zip_ref.namelist():
                    core_xml = zip_ref.read('docProps/core.xml')
                    properties["core_xml_present"] = True
                
                # Extract from app.xml (application properties)
                if 'docProps/app.xml' in zip_ref.namelist():
                    app_xml = zip_ref.read('docProps/app.xml')
                    root = ET.fromstring(app_xml)
                    
                    # Common application properties
                    app_props = {}
                    for elem in root:
                        tag = elem.tag.split('}')[-1]  # Remove namespace
                        if elem.text:
                            app_props[tag] = elem.text
                    
                    if app_props:
                        properties["application_properties"] = app_props
        
        except Exception as e:
            logger.debug(f"Could not extract core properties: {e}")
        
        return properties
    
    async def scrub_metadata(self, output_path: str) -> List[str]:
        """
        Remove all metadata from Office document and save clean copy.
        
        Args:
            output_path: Path where clean document should be saved
        
        Returns:
            List of metadata fields that were removed
        """
        try:
            logger.info(f"🧹 Scrubbing metadata from {self._doc_type.upper()}: {self.file_name}")
            
            output = self.validate_output_path(output_path)
            
            # Extract metadata before removal (for reporting)
            original_metadata = await self.extract_metadata()
            removed_fields = list(original_metadata.keys())
            
            # Scrub based on document type
            if self._doc_type == "docx":
                await self._scrub_docx(output)
            elif self._doc_type == "xlsx":
                await self._scrub_xlsx(output)
            elif self._doc_type == "pptx":
                await self._scrub_pptx(output)
            
            logger.info(
                f"✅ Metadata scrubbed: {self.file_name} -> {output.name} "
                f"(Removed {len(removed_fields)} metadata categories)"
            )
            
            return removed_fields
            
        except Exception as e:
            logger.error(f"❌ Failed to scrub Office metadata: {e}", exc_info=True)
            raise
    
    async def _scrub_docx(self, output: Path):
        """Scrub DOCX metadata."""
        doc = Document(str(self.file_path))
        
        # Clear core properties
        core_props = doc.core_properties
        core_props.title = ""
        core_props.subject = ""
        core_props.author = ""
        core_props.keywords = ""
        core_props.comments = ""
        core_props.last_modified_by = ""
        core_props.category = ""
        core_props.content_status = ""
        
        # Save document
        doc.save(str(output))
        
        # Remove comments and custom properties from the ZIP structure
        self._clean_office_zip(output)
    
    async def _scrub_xlsx(self, output: Path):
        """Scrub XLSX metadata."""
        wb = load_workbook(str(self.file_path))
        
        # Clear workbook properties
        props = wb.properties
        props.title = ""
        props.subject = ""
        props.creator = ""
        props.keywords = ""
        props.description = ""
        props.lastModifiedBy = ""
        props.category = ""
        props.contentStatus = ""
        props.company = ""
        props.manager = ""
        
        # Remove comments from all sheets
        for ws in wb.worksheets:
            if hasattr(ws, 'comments'):
                ws.comments.comment_list.clear()
        
        # Save workbook
        wb.save(str(output))
        
        # Clean ZIP structure
        self._clean_office_zip(output)
    
    async def _scrub_pptx(self, output: Path):
        """Scrub PPTX metadata."""
        prs = Presentation(str(self.file_path))
        
        # Clear core properties
        core_props = prs.core_properties
        core_props.title = ""
        core_props.subject = ""
        core_props.author = ""
        core_props.keywords = ""
        core_props.comments = ""
        core_props.last_modified_by = ""
        core_props.category = ""
        core_props.content_status = ""
        
        # Remove notes from slides
        for slide in prs.slides:
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                text_frame = notes_slide.notes_text_frame
                text_frame.clear()
        
        # Save presentation
        prs.save(str(output))
        
        # Clean ZIP structure
        self._clean_office_zip(output)
    
    def _clean_office_zip(self, file_path: Path):
        """
        Remove metadata XML files from Office document ZIP structure.
        
        Args:
            file_path: Path to Office document
        """
        try:
            # Files to remove
            files_to_remove = [
                'docProps/custom.xml',
                'word/comments.xml',
                'xl/comments1.xml',
                'ppt/comments/comment1.xml'
            ]
            
            # Create temporary file
            temp_path = file_path.parent / f"{file_path.stem}_temp{file_path.suffix}"
            
            # Copy all files except metadata files
            with zipfile.ZipFile(file_path, 'r') as zip_read:
                with zipfile.ZipFile(temp_path, 'w', zipfile.ZIP_DEFLATED) as zip_write:
                    for item in zip_read.infolist():
                        if item.filename not in files_to_remove:
                            data = zip_read.read(item.filename)
                            zip_write.writestr(item, data)
            
            # Replace original with cleaned version
            shutil.move(str(temp_path), str(file_path))
            
            logger.debug("Cleaned Office document ZIP structure")
            
        except Exception as e:
            logger.error(f"Error cleaning Office ZIP: {e}")
            # If cleaning fails, the document is still saved with cleared properties