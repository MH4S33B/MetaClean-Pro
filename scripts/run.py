#!/usr/bin/env python3
"""
run.py - Start MetaClean Pro Server

Python equivalent of run.sh for cross-platform compatibility.
"""
import os
import sys
import subprocess
import platform
from pathlib import Path


def get_project_root():
    """Get the project root directory (one level up from this script)."""
    return Path(__file__).parent.parent


def check_python():
    """Check if Python is available and return the executable path."""
    # Check for python3 first, then python
    python_executables = ['python3', 'python']
    
    for exe in python_executables:
        try:
            result = subprocess.run([exe, '--version'], 
                                  capture_output=True, 
                                  text=True)
            if result.returncode == 0:
                print(f"✓ Found Python: {exe}")
                return exe
        except FileNotFoundError:
            continue
    
    print("❌ Python is not installed. Please install Python 3.11+")
    sys.exit(1)


def activate_venv():
    """Activate virtual environment if it exists."""
    # Determine the virtual environment activation script path
    project_root = get_project_root()
    venv_dir = project_root / "venv"
    
    if venv_dir.exists():
        print("✓ Activating virtual environment...")
        
        if platform.system().lower() == "windows":
            activate_script = venv_dir / "Scripts" / "activate.bat"
        else:
            activate_script = venv_dir / "bin" / "activate"
        
        if activate_script.exists():
            # In Python, we can't directly activate a venv in the current process
            # Instead, we'll call Python using the venv's executable
            if platform.system().lower() == "windows":
                python_exe = venv_dir / "Scripts" / "python.exe"
            else:
                python_exe = venv_dir / "bin" / "python"
            
            if python_exe.exists():
                return str(python_exe)
    
    return check_python()


def install_dependencies(python_exe):
    """Install dependencies from requirements.txt."""
    print("📦 Checking dependencies...")
    
    try:
        result = subprocess.run([python_exe, "-m", "pip", "install", "-r", "requirements.txt"], 
                              capture_output=True, 
                              text=True,
                              cwd=get_project_root())
        
        if result.returncode != 0:
            print(f"❌ Failed to install dependencies: {result.stderr}")
            sys.exit(1)
        else:
            print("✓ Dependencies installed successfully")
    except Exception as e:
        print(f"❌ Error installing dependencies: {e}")
        sys.exit(1)


def ensure_directories():
    """Ensure required directories exist."""
    project_root = get_project_root()
    storage_dirs = [
        project_root / "backend" / "storage" / "uploads",
        project_root / "backend" / "storage" / "processed", 
        project_root / "backend" / "storage" / "jobs",
        project_root / "backend" / "storage" / "sessions"
    ]
    
    print("📂 Creating directories...")
    for directory in storage_dirs:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created: {directory}")


def main():
    """Main function to run the MetaClean Pro server."""
    print("🚀 Starting MetaClean Pro...")
    
    # Change to project root directory
    project_root = get_project_root()
    os.chdir(project_root)
    print(f"📂 Working directory: {os.getcwd()}")
    
    # Activate virtual environment if it exists, otherwise check for Python
    python_exe = activate_venv()
    
    # Install dependencies
    install_dependencies(python_exe)
    
    # Ensure directories exist
    ensure_directories()
    
    # Run the server
    print("✅ Server running at http://127.0.0.1:8000")
    print("📝 Logs: backend/app.log")
    print("\nPress Ctrl+C to stop the server")
    
    try:
        # Run with uvicorn
        result = subprocess.run([
            python_exe, "-m", "uvicorn", 
            "backend.main:app", 
            "--host", "127.0.0.1", 
            "--port", "8000", 
            "--reload"
        ], cwd=project_root)
        
        # If the subprocess exits, exit with the same code
        sys.exit(result.returncode if result.returncode is not None else 0)
        
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error running server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()