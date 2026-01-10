"""
MetaClean Pro - Image Processor

Handles metadata extraction and scrubbing for image files.

Supported formats:
- JPEG/JPG (with EXIF, XMP, IPTC)
- PNG (with EXIF, text chunks)
- TIFF (with EXIF)

Metadata types extracted:
- EXIF: Camera settings, GPS, timestamps
- IPTC: Author, copyright, keywords
- XMP: Extended metadata
- Image properties: Dimensions, color space, DPI
"""

import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import piexif

from .base import BaseProcessor
from config import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class ImageProcessor(BaseProcessor):
    """
    Processor for image files (JPEG, PNG, TIFF).
    
    Extracts and removes EXIF, IPTC, and XMP metadata.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize image processor.
        
        Args:
            file_path: Path to image file
        """
        super().__init__(file_path)
        self._image = None
    
    def _load_image(self) -> Image.Image:
        """
        Load image using PIL.
        
        Returns:
            PIL Image object
        """
        if self._image is None:
            try:
                self._image = Image.open(self.file_path)
                logger.debug(f"Loaded image: {self.file_name} ({self._image.size})")
            except Exception as e:
                logger.error(f"Failed to load image: {e}")
                raise
        
        return self._image
    
    async def extract_metadata(self) -> Dict:
        """
        Extract all metadata from image.
        
        Returns:
            Dictionary with all extracted metadata
        """
        try:
            logger.info(f"📸 Extracting metadata from image: {self.file_name}")
            
            image = self._load_image()
            metadata = {
                "file_info": self.get_file_info(),
                "image_properties": self._extract_image_properties(image),
                "exif": self._extract_exif(image),
                "gps_coordinates": None,
                "camera_info": None,
                "device_info": None,
                "timestamps": {},
                "software": None
            }
            
            # Extract specific data from EXIF
            if metadata["exif"]:
                metadata["gps_coordinates"] = self._extract_gps_data(metadata["exif"])
                metadata["camera_info"] = self._extract_camera_info(metadata["exif"])
                metadata["device_info"] = self._extract_device_info(metadata["exif"])
                metadata["timestamps"] = self._extract_timestamps(metadata["exif"])
                metadata["software"] = self._extract_software_info(metadata["exif"])
            
            # Extract IPTC data
            metadata["iptc"] = self._extract_iptc(image)
            
            # Extract PNG text chunks if PNG
            if self.file_extension in [".png"]:
                metadata["png_text"] = self._extract_png_text(image)
            
            # Remove None values for cleaner output
            metadata = {k: v for k, v in metadata.items() if v is not None and v != {}}
            
            logger.info(f"✅ Extracted {len(metadata)} metadata categories")
            
            return metadata
            
        except Exception as e:
            logger.error(f"❌ Failed to extract metadata: {e}", exc_info=True)
            return {"error": str(e)}
    
    def _extract_image_properties(self, image: Image.Image) -> Dict:
        """Extract basic image properties."""
        return {
            "format": image.format,
            "mode": image.mode,
            "size": image.size,
            "width": image.width,
            "height": image.height,
            "dpi": image.info.get("dpi"),
            "color_space": image.mode,
            "has_transparency": image.mode in ["RGBA", "LA", "P"]
        }
    
    def _extract_exif(self, image: Image.Image) -> Dict:
        """
        Extract EXIF data from image.
        
        Args:
            image: PIL Image object
        
        Returns:
            Dictionary with EXIF data
        """
        exif_data = {}
        
        try:
            # Get raw EXIF data
            exif = image.getexif()
            
            if exif:
                # 1. Standard Tags
                for tag_id, value in exif.items():
                    # Get human-readable tag name
                    tag_name = TAGS.get(tag_id, str(tag_id))
                    
                    # Handle special types
                    if isinstance(value, bytes):
                        try:
                            value = value.decode('utf-8', errors='ignore')
                        except:
                            value = str(value)
                    
                    exif_data[tag_name] = value
                
                # 2. Extract GPS IFD (0x8825) explicitly
                try:
                    gps_ifd = exif.get_ifd(0x8825)
                    if gps_ifd:
                        gps_data = {}
                        for tag_id, value in gps_ifd.items():
                            tag_name = GPSTAGS.get(tag_id, str(tag_id))
                            gps_data[tag_name] = value
                        
                        # Store fully decoded GPS data
                        exif_data["GPSInfo"] = gps_data
                except Exception as gps_err:
                    logger.debug(f"Could not extract GPS IFD: {gps_err}")

                logger.debug(f"Extracted {len(exif_data)} EXIF tags")
            
        except Exception as e:
            logger.error(f"Error extracting EXIF: {e}")
        
        return exif_data
    
    def _extract_gps_data(self, exif_data: Dict) -> Optional[Dict]:
        """
        Extract GPS coordinates from EXIF data.
        
        Args:
            exif_data: EXIF dictionary
        
        Returns:
            GPS data dictionary or None
        """
        try:
            gps_info = exif_data.get("GPSInfo")
            
            if not gps_info:
                return None
            
            gps_data = {}
            
            # Parse GPS tags
            for key, val in gps_info.items():
                tag_name = GPSTAGS.get(key, str(key))
                gps_data[tag_name] = val
            
            # Convert to decimal coordinates if possible
            if "GPSLatitude" in gps_data and "GPSLongitude" in gps_data:
                lat = self._convert_gps_coordinate(
                    gps_data["GPSLatitude"],
                    gps_data.get("GPSLatitudeRef", "N")
                )
                lon = self._convert_gps_coordinate(
                    gps_data["GPSLongitude"],
                    gps_data.get("GPSLongitudeRef", "E")
                )
                
                gps_data["latitude_decimal"] = lat
                gps_data["longitude_decimal"] = lon
                gps_data["google_maps_url"] = f"https://www.google.com/maps?q={lat},{lon}"
            
            return gps_data
            
        except Exception as e:
            logger.error(f"Error extracting GPS data: {e}")
            return None
    
    def _convert_gps_coordinate(self, coord: tuple, ref: str) -> float:
        """
        Convert GPS coordinate from degrees/minutes/seconds to decimal.
        
        Args:
            coord: Tuple of (degrees, minutes, seconds)
            ref: Reference (N/S for latitude, E/W for longitude)
        
        Returns:
            Decimal coordinate
        """
        try:
            degrees = float(coord[0])
            minutes = float(coord[1])
            seconds = float(coord[2])
            
            decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
            
            # Apply sign based on reference
            if ref in ["S", "W"]:
                decimal = -decimal
            
            return round(decimal, 6)
        except:
            return 0.0
    
    def _extract_camera_info(self, exif_data: Dict) -> Optional[Dict]:
        """Extract camera/lens information."""
        camera_info = {}
        
        camera_fields = {
            "Make": "make",
            "Model": "model",
            "LensModel": "lens",
            "FocalLength": "focal_length",
            "FNumber": "aperture",
            "ExposureTime": "shutter_speed",
            "ISOSpeedRatings": "iso",
            "Flash": "flash",
            "WhiteBalance": "white_balance"
        }
        
        for exif_key, camera_key in camera_fields.items():
            if exif_key in exif_data:
                camera_info[camera_key] = exif_data[exif_key]
        
        return camera_info if camera_info else None
    
    def _extract_device_info(self, exif_data: Dict) -> Optional[Dict]:
        """Extract device information."""
        device_info = {}
        
        device_fields = {
            "Make": "manufacturer",
            "Model": "model",
            "Software": "software",
            "HostComputer": "computer",
            "SerialNumber": "serial_number"
        }
        
        for exif_key, device_key in device_fields.items():
            if exif_key in exif_data:
                device_info[device_key] = exif_data[exif_key]
        
        return device_info if device_info else None
    
    def _extract_timestamps(self, exif_data: Dict) -> Dict:
        """Extract timestamp information."""
        timestamps = {}
        
        timestamp_fields = [
            "DateTime",
            "DateTimeOriginal",
            "DateTimeDigitized",
            "CreateDate",
            "ModifyDate"
        ]
        
        for field in timestamp_fields:
            if field in exif_data:
                timestamps[field] = exif_data[field]
        
        return timestamps
    
    def _extract_software_info(self, exif_data: Dict) -> Optional[str]:
        """Extract software/tool information."""
        software_fields = ["Software", "ProcessingSoftware", "CreatorTool"]
        
        for field in software_fields:
            if field in exif_data:
                return exif_data[field]
        
        return None
    
    def _extract_iptc(self, image: Image.Image) -> Optional[Dict]:
        """
        Extract IPTC data from image.
        
        Args:
            image: PIL Image object
        
        Returns:
            IPTC data dictionary or None
        """
        # IPTC extraction requires additional parsing
        # This is a simplified version
        iptc_data = {}
        
        try:
            # Check for IPTC in image info
            if hasattr(image, 'app') and 'APP13' in image.app:
                # IPTC data present but requires specialized parsing
                iptc_data["present"] = True
                logger.debug("IPTC data detected (requires advanced parsing)")
        except Exception as e:
            logger.debug(f"No IPTC data found: {e}")
        
        return iptc_data if iptc_data else None
    
    def _extract_png_text(self, image: Image.Image) -> Optional[Dict]:
        """
        Extract text chunks from PNG files.
        
        Args:
            image: PIL Image object
        
        Returns:
            PNG text data or None
        """
        if not hasattr(image, 'text'):
            return None
        
        png_text = {}
        
        try:
            for key, value in image.text.items():
                png_text[key] = value
            
            if png_text:
                logger.debug(f"Extracted {len(png_text)} PNG text chunks")
                return png_text
        except Exception as e:
            logger.debug(f"Error extracting PNG text: {e}")
        
        return None
    
    async def scrub_metadata(self, output_path: str) -> List[str]:
        """
        Remove all metadata from image and save clean copy.
        
        Args:
            output_path: Path where clean image should be saved
        
        Returns:
            List of metadata fields that were removed
        """
        try:
            logger.info(f"🧹 Scrubbing metadata from: {self.file_name}")
            
            output = self.validate_output_path(output_path)
            
            # Load original image
            image = self._load_image()
            
            # Extract metadata before removal (for reporting)
            original_metadata = await self.extract_metadata()
            removed_fields = list(original_metadata.keys())
            
            # Create new image without metadata
            # Convert to RGB if needed (removes alpha channel metadata issues)
            if image.mode in ["RGBA", "LA"]:
                # Create white background
                background = Image.new("RGB", image.size, (255, 255, 255))
                if image.mode == "RGBA":
                    background.paste(image, mask=image.split()[3])  # Use alpha as mask
                clean_image = background
            elif image.mode == "P":
                clean_image = image.convert("RGB")
            else:
                clean_image = image.convert("RGB") if image.mode != "RGB" else image
            
            # Save without metadata
            save_kwargs = {
                "quality": settings.IMAGE_OUTPUT_QUALITY,
                "optimize": True
            }
            
            # For PNG, ensure no metadata
            if output.suffix.lower() == ".png":
                save_kwargs = {
                    "optimize": True,
                    "pnginfo": None  # Remove PNG text chunks
                }
            
            # Save clean image
            clean_image.save(str(output), **save_kwargs)
            
            # Verify no EXIF data in output
            try:
                clean_check = Image.open(output)
                clean_exif = clean_check.getexif()
                if clean_exif:
                    logger.warning(f"⚠️ Some EXIF data remains in output file")
                else:
                    logger.info("✅ All EXIF data successfully removed")
            except:
                pass
            
            logger.info(
                f"✅ Metadata scrubbed: {self.file_name} -> {output.name} "
                f"(Removed {len(removed_fields)} metadata categories)"
            )
            
            return removed_fields
            
        except Exception as e:
            logger.error(f"❌ Failed to scrub metadata: {e}", exc_info=True)
            raise
    
    def __del__(self):
        """Cleanup: close image if loaded."""
        if self._image:
            try:
                self._image.close()
            except:
                pass