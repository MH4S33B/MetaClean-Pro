#!/usr/bin/env python3
"""
cleanup.py - Clean all temporary files

Python equivalent of cleanup.sh for cross-platform compatibility.
"""
import os
import shutil
from pathlib import Path


def get_project_root():
    """Get the project root directory (one level up from this script)."""
    return Path(__file__).parent.parent


def main():
    """Main function to clean temporary files."""
    # Change to project root directory
    project_root = get_project_root()
    os.chdir(project_root)
    
    print(f"🧹 Cleaning up MetaClean Pro storage in: {os.getcwd()}/backend/storage")
    
    storage_dir = Path("backend/storage")
    
    if storage_dir.exists():
        # Define directories to clean
        clean_dirs = [
            storage_dir / "uploads",
            storage_dir / "processed", 
            storage_dir / "jobs",
            storage_dir / "sessions"
        ]
        
        for clean_dir in clean_dirs:
            if clean_dir.exists():
                # Remove all contents of the directory but keep the directory itself
                for item in clean_dir.iterdir():
                    if item.is_file():
                        item.unlink()  # Remove file
                    elif item.is_dir():
                        shutil.rmtree(item)  # Remove directory and its contents
        
        print("✅ Cleaned: uploads, processed, jobs, sessions")
    else:
        print(f"⚠️ Storage directory not found: {storage_dir}")
    
    print("Done.")


if __name__ == "__main__":
    main()