
import sys
import os
import asyncio
from pathlib import Path
import json

# Force unbuffered output
sys.stdout.reconfigure(encoding='utf-8')

# Add backend to path
sys.path.append(str(Path(__file__).parent))

try:
    from processors.image import ImageProcessor
except ImportError as e:
    print(f"Import Error: {e}")
    sys.exit(1)

async def main():
    image_path = r"C:/Users/Lenovo/.gemini/antigravity/brain/06a0f145-1c6c-4792-9460-262943765a23/uploaded_image_1_1767734747646.jpg"
    
    if not os.path.exists(image_path):
        print(f"File not found: {image_path}")
        return

    print(f"Analyzing: {image_path}", flush=True)
    
    try:
        processor = ImageProcessor(image_path)
        metadata = await processor.extract_metadata()
        
        print("\n--- GPS DATA ---", flush=True)
        print(metadata.get("gps_coordinates"), flush=True)
        
        print("\n--- RAW EXIF (First 20 keys) ---", flush=True)
        exif = metadata.get("exif", {})
        count = 0
        for k, v in exif.items():
            if count > 20: break
            # sanitize value for printing
            str_val = str(v)
            if len(str_val) > 100: str_val = str_val[:100] + "..."
            print(f"{k}: {str_val}", flush=True)
            count += 1
            
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
