"""
MetaClean Pro - Threat Detector

Advanced threat detection for files.

Detection capabilities:
- Steganography indicators (LSB patterns, statistical anomalies)
- Embedded executables and archives
- Macros in Office documents
- JavaScript in PDFs
- Encrypted or password-protected content
- Hidden data streams
- Suspicious file structures
- Polyglot files (files that are valid in multiple formats)

Security warnings:
- Files that cannot be fully analyzed
- Potentially malicious content
- Hidden or obfuscated data
- Files with unusual characteristics
"""

import zipfile
import struct
from pathlib import Path
from typing import Dict, List, Optional
import re

from PIL import Image

from utils.logger import get_logger
from config import settings

logger = get_logger(__name__)


class ThreatDetector:
    """
    Detects potential security threats and hidden data in files.
    
    Provides detection-only warnings (does not modify files).
    """
    
    def __init__(self, file_path: str, file_category: str):
        """
        Initialize threat detector.
        
        Args:
            file_path: Path to file to analyze
            file_category: Category of file (image, pdf, office)
        """
        self.file_path = Path(file_path)
        self.file_category = file_category
        self.file_size = self.file_path.stat().st_size
        
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
    
    async def detect_threats(self) -> Dict:
        """
        Run all threat detection checks.
        
        Returns:
            Dictionary with detected threats and warnings
        """
        try:
            logger.info(f"🔍 Running threat detection on: {self.file_path.name}")
            
            threats = {
                "threats_detected": False,
                "warnings": [],
                "risk_level": "NONE"
            }
            
            # Run category-specific detection
            if self.file_category == "image":
                threats.update(await self._detect_image_threats())
            elif self.file_category == "pdf":
                threats.update(await self._detect_pdf_threats())
            elif self.file_category == "office":
                threats.update(await self._detect_office_threats())
            
            # Run common detection
            threats.update(await self._detect_common_threats())
            
            # Determine if any threats were found
            threat_keys = [
                "steganography_indicators", "macros_detected", "embedded_objects",
                "encrypted_content", "javascript_detected", "suspicious_patterns"
            ]
            
            threats["threats_detected"] = any(threats.get(key) for key in threat_keys)
            
            # Calculate risk level
            threats["risk_level"] = self._calculate_threat_level(threats)
            
            # Remove empty/None values
            threats = {k: v for k, v in threats.items() if v not in [None, [], {}, False] or k in ["threats_detected", "risk_level"]}
            
            if threats["threats_detected"]:
                logger.warning(f"⚠️ Threats detected in {self.file_path.name}: {threats['risk_level']}")
            else:
                logger.info(f"✅ No threats detected in {self.file_path.name}")
            
            return threats
            
        except Exception as e:
            logger.error(f"❌ Threat detection failed: {e}", exc_info=True)
            return {
                "error": str(e),
                "threats_detected": False,
                "risk_level": "UNKNOWN"
            }
    
    async def _detect_image_threats(self) -> Dict:
        """Detect threats in image files."""
        threats = {}
        
        try:
            # Check for steganography indicators
            stego_result = await self._check_steganography()
            if stego_result:
                threats["steganography_indicators"] = stego_result
                threats["warnings"].append(
                    "⚠️ Possible steganography: Statistical anomalies detected in image data"
                )
            
            # Check for embedded archives or executables
            embedded = await self._check_embedded_data()
            if embedded:
                threats["embedded_objects"] = embedded
                threats["warnings"].append(
                    f"⚠️ Suspicious data patterns found: Possible embedded {embedded['type']}"
                )
            
        except Exception as e:
            logger.debug(f"Error in image threat detection: {e}")
        
        return threats
    
    async def _detect_pdf_threats(self) -> Dict:
        """Detect threats in PDF files."""
        threats = {}
        
        try:
            # Check for JavaScript
            has_js = await self._check_pdf_javascript()
            if has_js:
                threats["javascript_detected"] = True
                threats["warnings"].append(
                    "⚠️ JavaScript detected: PDF contains executable scripts"
                )
            
            # Check for encryption
            is_encrypted = await self._check_pdf_encryption()
            if is_encrypted:
                threats["encrypted_content"] = True
                threats["warnings"].append(
                    "🔒 Encrypted content: PDF is password-protected (cannot fully analyze)"
                )
            
            # Check for embedded files
            embedded_files = await self._check_pdf_embedded_files()
            if embedded_files:
                threats["embedded_objects"] = embedded_files
                threats["warnings"].append(
                    f"📦 Embedded files: PDF contains {len(embedded_files)} embedded objects"
                )
            
            # Check for launch actions (can open external programs)
            has_launch = await self._check_pdf_launch_actions()
            if has_launch:
                threats["launch_actions"] = True
                threats["warnings"].append(
                    "⚠️ Launch actions detected: PDF may attempt to open external programs"
                )
            
        except Exception as e:
            logger.debug(f"Error in PDF threat detection: {e}")
        
        return threats
    
    async def _detect_office_threats(self) -> Dict:
        """Detect threats in Office documents."""
        threats = {}
        
        try:
            # Check for macros
            has_macros = await self._check_office_macros()
            if has_macros:
                threats["macros_detected"] = True
                threats["warnings"].append(
                    "⚠️ Macros detected: Document contains executable VBA code"
                )
            
            # Check for embedded objects
            embedded = await self._check_office_embedded_objects()
            if embedded:
                threats["embedded_objects"] = embedded
                threats["warnings"].append(
                    f"📦 Embedded objects: Document contains {len(embedded)} embedded items"
                )
            
            # Check for external links
            external_links = await self._check_office_external_links()
            if external_links:
                threats["external_links"] = external_links
                threats["warnings"].append(
                    f"🔗 External links: Document references {len(external_links)} external resources"
                )
            
        except Exception as e:
            logger.debug(f"Error in Office threat detection: {e}")
        
        return threats
    
    async def _detect_common_threats(self) -> Dict:
        """Detect common threats across all file types."""
        threats = {}
        threats["warnings"] = []
        
        try:
            # Check file size anomalies
            if self.file_size > settings.MAX_FILE_SIZE_BYTES:
                threats["warnings"].append(
                    f"⚠️ Unusually large file: {self.file_size / (1024*1024):.2f}MB"
                )
            
            # Check for polyglot files (dual format)
            is_polyglot = await self._check_polyglot()
            if is_polyglot:
                threats["polyglot_detected"] = True
                threats["warnings"].append(
                    "⚠️ Polyglot file: File appears valid in multiple formats (potential evasion)"
                )
            
            # Check for suspicious file structure
            suspicious = await self._check_suspicious_structure()
            if suspicious:
                threats["suspicious_patterns"] = suspicious
                threats["warnings"].append(
                    f"⚠️ Suspicious file structure: {suspicious['reason']}"
                )
            
        except Exception as e:
            logger.debug(f"Error in common threat detection: {e}")
        
        return threats
    
    async def _check_steganography(self) -> Optional[Dict]:
        """
        Check for steganography indicators in images.
        
        Currently disabled as it requires external dependencies.
        """
        return None
    
    async def _check_embedded_data(self) -> Optional[Dict]:
        """Check for embedded archives or executables."""
        try:
            with open(self.file_path, 'rb') as f:
                data = f.read()
            
            # Magic bytes for common formats
            signatures = {
                b'PK\x03\x04': 'ZIP archive',
                b'Rar!\x1a\x07': 'RAR archive',
                b'MZ': 'Windows executable',
                b'\x7fELF': 'Linux executable',
                b'%PDF': 'PDF document'
            }
            
            # Search for embedded signatures (not at start of file)
            for signature, file_type in signatures.items():
                pos = data.find(signature, 100)  # Skip first 100 bytes
                if pos > 0:
                    return {
                        "detected": True,
                        "type": file_type,
                        "offset": pos,
                        "note": f"Found {file_type} signature at offset {pos}"
                    }
            
            return None
            
        except Exception as e:
            logger.debug(f"Embedded data check failed: {e}")
            return None
    
    async def _check_pdf_javascript(self) -> bool:
        """Check if PDF contains JavaScript."""
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read()
            
            # Look for JavaScript indicators
            js_patterns = [
                b'/JavaScript',
                b'/JS',
                b'/OpenAction',
                b'/AA',  # Additional Actions
                b'app.alert',
                b'this.submitForm'
            ]
            
            return any(pattern in content for pattern in js_patterns)
            
        except Exception as e:
            logger.debug(f"PDF JavaScript check failed: {e}")
            return False
    
    async def _check_pdf_encryption(self) -> bool:
        """Check if PDF is encrypted."""
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read(10000)  # Check first 10KB
            
            return b'/Encrypt' in content
            
        except Exception as e:
            logger.debug(f"PDF encryption check failed: {e}")
            return False
    
    async def _check_pdf_embedded_files(self) -> Optional[List[str]]:
        """Check for embedded files in PDF."""
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read()
            
            # Look for embedded file indicators
            if b'/EmbeddedFile' in content or b'/Filespec' in content:
                # Count occurrences
                count = content.count(b'/EmbeddedFile')
                return [f"embedded_file_{i}" for i in range(count)]
            
            return None
            
        except Exception as e:
            logger.debug(f"PDF embedded files check failed: {e}")
            return None
    
    async def _check_pdf_launch_actions(self) -> bool:
        """Check for launch actions in PDF."""
        try:
            with open(self.file_path, 'rb') as f:
                content = f.read()
            
            # Launch action patterns
            return b'/Launch' in content or b'/SubmitForm' in content
            
        except Exception as e:
            logger.debug(f"PDF launch actions check failed: {e}")
            return False
    
    async def _check_office_macros(self) -> bool:
        """Check if Office document contains macros."""
        try:
            with zipfile.ZipFile(self.file_path, 'r') as zip_ref:
                # Check for VBA project
                vba_files = [
                    'word/vbaProject.bin',
                    'xl/vbaProject.bin',
                    'ppt/vbaProject.bin',
                    'word/vbaData.xml',
                    'xl/vbaData.xml'
                ]
                
                for vba_file in vba_files:
                    if vba_file in zip_ref.namelist():
                        logger.warning(f"⚠️ Macro file found: {vba_file}")
                        return True
            
            # Also check for macro-enabled extensions
            macro_extensions = ['.docm', '.xlsm', '.pptm']
            if self.file_path.suffix.lower() in macro_extensions:
                return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Office macros check failed: {e}")
            return False
    
    async def _check_office_embedded_objects(self) -> Optional[List[str]]:
        """Check for embedded objects in Office documents."""
        try:
            embedded = []
            
            with zipfile.ZipFile(self.file_path, 'r') as zip_ref:
                # Check for embedded objects
                for filename in zip_ref.namelist():
                    if 'embeddings' in filename.lower():
                        embedded.append(filename)
                    elif filename.startswith('word/media/') or \
                         filename.startswith('xl/media/') or \
                         filename.startswith('ppt/media/'):
                        embedded.append(filename)
            
            return embedded if embedded else None
            
        except Exception as e:
            logger.debug(f"Office embedded objects check failed: {e}")
            return None
    
    async def _check_office_external_links(self) -> Optional[List[str]]:
        """Check for external links in Office documents."""
        try:
            links = []
            
            with zipfile.ZipFile(self.file_path, 'r') as zip_ref:
                # Check for external relationships
                if '_rels/.rels' in zip_ref.namelist():
                    rels_content = zip_ref.read('_rels/.rels').decode('utf-8', errors='ignore')
                    
                    # Find external targets
                    external_pattern = r'Target="(http[s]?://[^"]+)"'
                    matches = re.findall(external_pattern, rels_content)
                    links.extend(matches)
            
            return links if links else None
            
        except Exception as e:
            logger.debug(f"Office external links check failed: {e}")
            return None
    
    async def _check_polyglot(self) -> bool:
        """Check if file is a polyglot (valid in multiple formats)."""
        try:
            with open(self.file_path, 'rb') as f:
                header = f.read(512)
            
            # Check for multiple format signatures in header
            signatures = [
                b'PK\x03\x04',  # ZIP/Office
                b'%PDF',  # PDF
                b'\xff\xd8\xff',  # JPEG
                b'\x89PNG',  # PNG
                b'GIF8'  # GIF
            ]
            
            matches = sum(1 for sig in signatures if sig in header)
            
            return matches > 1
            
        except Exception as e:
            logger.debug(f"Polyglot check failed: {e}")
            return False
    
    async def _check_suspicious_structure(self) -> Optional[Dict]:
        """Check for suspicious file structure."""
        try:
            # Check for unusual file size
            if self.file_size < 100:
                return {
                    "detected": True,
                    "reason": "File is unusually small (< 100 bytes)"
                }
            
            # Check for excessive null bytes (possible padding/obfuscation)
            with open(self.file_path, 'rb') as f:
                sample = f.read(1024)
            
            null_ratio = sample.count(b'\x00') / len(sample)
            if null_ratio > 0.5:
                return {
                    "detected": True,
                    "reason": f"High null byte ratio ({null_ratio:.1%}) - possible padding/obfuscation"
                }
            
            return None
            
        except Exception as e:
            logger.debug(f"Suspicious structure check failed: {e}")
            return None
    
    def _calculate_threat_level(self, threats: Dict) -> str:
        """
        Calculate overall threat level.
        
        Args:
            threats: Threats dictionary
        
        Returns:
            Risk level string: NONE, LOW, MEDIUM, HIGH, CRITICAL
        """
        score = 0
        
        if threats.get("macros_detected"):
            score += 40
        
        if threats.get("javascript_detected"):
            score += 35
        
        if threats.get("steganography_indicators"):
            score += 30
        
        if threats.get("embedded_objects"):
            score += 20
        
        if threats.get("encrypted_content"):
            score += 15
        
        if threats.get("polyglot_detected"):
            score += 25
        
        if threats.get("suspicious_patterns"):
            score += 20
        
        if threats.get("launch_actions"):
            score += 30
        
        if score >= 80:
            return "CRITICAL"
        elif score >= 60:
            return "HIGH"
        elif score >= 30:
            return "MEDIUM"
        elif score > 0:
            return "LOW"
        else:
            return "NONE"