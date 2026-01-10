<div align="center">

```

███╗   ███╗███████╗████████╗ █████╗  ██████╗██╗     ███████╗ █████╗ ███╗   ██╗
████╗ ████║██╔════╝╚══██╔══╝██╔══██╗██╔════╝██║     ██╔════╝██╔══██╗████╗  ██║
██╔████╔██║█████╗     ██║   ███████║██║     ██║     █████╗  ███████║██╔██╗ ██║
██║╚██╔╝██║██╔══╝     ██║   ██╔══██║██║     ██║     ██╔══╝  ██╔══██║██║╚██╗██║
██║ ╚═╝ ██║███████╗   ██║   ██║  ██║╚██████╗███████╗███████╗██║  ██║██║ ╚████║
╚═╝     ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝  ╚PRO╝

```

**Advanced Metadata Removal & Privacy Protection Suite**

*Zero-Knowledge, Air-Gapped Processing with Advanced Threat Detection*

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Security: Air-Gapped](https://img.shields.io/badge/Security-Air--Gapped-green.svg)](docs/SECURITY.md)



</div>

---

## 🎯 Overview

MetaClean Pro is a **production-grade privacy protection tool** designed to identify and irreversibly remove sensitive hidden metadata from images, documents, and PDFs. It provides comprehensive privacy protection for security-conscious users who need to ensure no PII (Personally Identifiable Information) or tracking data is leaked when sharing files.

### Why MetaClean Pro?

**Traditional metadata tools leave traces and lack security.** MetaClean Pro focuses on complete elimination and operational security:

- 🔒 **Air-Gapped Processing** - 100% local processing, no external connections
- 🛡️ **Zero-Knowledge Architecture** - No data leaves your machine
- 📊 **Advanced Privacy Scoring** - Risk assessment and scoring system
- ⚡ **Multi-Format Support** - Images, PDFs, and Office documents
- 🕵️ **Threat Detection** - Identifies steganography and malicious content
- 🎨 **Modern UI/UX** - Glassmorphism design with accessibility features

**Protect your digital privacy with military-grade sanitization.**

---

## ✨ Features

### Core Capabilities

- **🔍 Comprehensive Metadata Analysis**
  - Deep scans for GPS coordinates, author information, device identifiers
  - Full revision history detection
  - Camera settings and timestamp analysis
  - Thumbnail and preview removal

- **🧹 Deep Scrubbing Engine**
  - Permanently removes all metadata layers (EXIF, XMP, IPTC, etc.)
  - Maintains high file quality during processing
  - Rebuilds file structures to eliminate hidden streams
  - Before/after comparison reports

- **🕵️‍♂️ Advanced Threat Detection**
  - **Steganography Detection**: Identifies LSB (Least Significant Bit) patterns and statistical anomalies
  - **Extraction Utility**: Built-in capability to detect hidden data in images
  - **Deep LSB Scrubbing**: Destroys concealed data by randomizing LSB bits
  - **Macro Detection**: Flags malicious JavaScript in PDFs and suspicious Office macros
  - **Polyglot File Detection**: Identifies file format evasions

- **📈 Privacy Scoring & Reporting**
  - Generates Privacy Health Scores for every file
  - Detailed risk assessments and threat evaluations
  - Before/after verification reports
  - Compliance reporting capabilities

- **⚡ Performance & Scalability**
  - Batch processing with progress tracking
  - Concurrent file handling with rate limiting
  - Asynchronous processing for optimal performance


### User Experience

- **🎨 Modern Glassmorphism UI** - Sleek, futuristic interface design
- **🌙 Dark/Light Theme Toggle** - Adaptive theming with localStorage persistence
- **♿ Accessibility First** - Keyboard navigation and ARIA support
- **📱 Mobile Responsive** - Works seamlessly on all devices
- **🎯 Drag & Drop** - Intuitive file handling with folder support
- **⚙️ Preset Management** - Save and reuse processing configurations

### Security & Privacy

- **🔒 Zero Telemetry** - No data collection, logging, or tracking
- **🌐 Air-Gapped by Design** - No external network calls
- **🗑️ Secure Deletion** - Automatic cleanup of temporary files
- **🔐 Input Validation** - Comprehensive file type and size checks
- **🛡️ Threat Isolation** - Sandbox-style file processing

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- Windows/Linux/macOS
- Modern web browser (Chrome, Firefox, Edge)

### Installation

```bash
# Clone the repository
git clone https://github.com/MH4S33B/MetaClean-Pro.git
cd MetaClean-Pro

# Install dependencies
pip install -r requirements.txt
```

### Running the Application

#### Using the Run Script (Recommended)
```bash
# Cross-platform execution
python scripts/run.py
```

#### Manual Start
```bash
# Using Uvicorn
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Or using Python directly
python -m backend.main
```

After starting, access the web interface at: **[http://localhost:8000](http://localhost:8000)**

## Usage Guide

1. **Access UI**: Open `http://localhost:8000`
2. **Upload**: Drag & drop files or click to select.
3. **Analyze**: View metadata risks and privacy scores.
4. **Scrub**: Clean files with one-click processing.
5. **Download**: Get sanitized copies of your files.
6. **Cleanup**: Use `python scripts/cleanup.py` to manually clean temporary files.

---

## 📁 Supported Formats

| Category | Formats | Metadata & Security Features |
| :--- | :--- | :--- |
| **Images** | `.jpg`, `.jpeg`, `.png`, `.tiff` | EXIF, GPS, Camera Info, LSB Steganography, Thumbnails |
| **Documents** | `.pdf` | Author, Creator, Keywords, JavaScript, Embedded Files, Launch Actions |
| **Office** | `.docx`, `.xlsx`, `.pptx` | Tracked Changes, Revision History, Hidden Comments, VBA Macros |

### Advanced Processing Capabilities

- **Image Processing**: Full EXIF/XMP/IPTC removal, GPS coordinate elimination, camera fingerprint removal
- **PDF Processing**: JavaScript detection, embedded file extraction, form data removal, encryption metadata
- **Office Processing**: Macro detection, revision history elimination, personal template cleanup, hidden slide removal

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│            Web Interface (HTML/CSS/JS)                  │
│  ┌──────────────┬──────────────┬─────────────────────┐  │
│  │  Analysis UI │  Scrubbing UI│   Batch Management  │  │
│  └──────────────┴──────────────┴─────────────────────┘  │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP REST API (FastAPI)
┌──────────────────────▼──────────────────────────────────┐
│              MetaClean Pro Server (Python)              │
│   ┌──────────────────────────────────────────────────┐  │
│   │      API Endpoints: /api/upload /api/analyze     │  │
│   │        /api/scrub /api/batch /api/health         │  │
│   └──────────────────┬───────────────────────────────┘  │
│                      │                                  │
│   ┌──────────────────▼───────────────────────────────┐  │
│   │         Processing Engine (Async)                │  │
│   │   ┌──────────┬──────────┬───────────────────┐    │  │
│   │   │ Analysis │ Scrubbing│   Threat Detection│    │  │
│   │   └──────────┴──────────┴───────────────────┘    │  │
│   └──────────────────┬───────────────────────────────┘  │
│                      │                                  │
│   ┌──────────────────▼───────────────────────────────┐  │
│   │         File Processors (Specialized)            │  │
│   │   [Image] [PDF] [Office] [Security Checks]       │  │
│   └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Technology Stack

**Backend:**
- **FastAPI** - High-performance web framework with async support
- **Pydantic** - Data validation and settings management
- **Pillow** - Image processing and metadata extraction
- **PyPDF2** - PDF metadata handling and processing
- **openpyxl/pptx/docx** - Office document processing
- **piexif** - Advanced EXIF manipulation

**Frontend:**
- **Vanilla JavaScript** - No framework overhead for performance
- **TailwindCSS** - Utility-first styling with custom configuration
- **Font Awesome** - Iconography system
- **Glassmorphism UI** - Modern aesthetic design principles

**Security & Utilities:**
- **File Type Validation** - MIME type and extension verification
- **Rate Limiting** - Prevents abuse and ensures system stability
- **Automatic Cleanup** - Temporary file management with TTL
- **Job Persistence** - localStorage-based job tracking

---

## 🔧 Configuration

### Environment Variables

Modify `backend/config.py` for core settings:

```python
# Security
SECRET_KEY = "your-secret-key-here"  # Change in production!
ADMIN_PASSWORD = "admin123"  # Default admin password

# Network
HOST = "127.0.0.1"    # Server binding
PORT = 8000           # Web interface port

# File Handling
MAX_FILE_SIZE_MB = 50    # Maximum per file
MAX_BATCH_SIZE = 100     # Maximum files per batch
CLEANUP_HOURS = 1        # Auto-delete after hours

# Privacy Settings
PRIVACY_MODE = True      # Paranoid security settings
TELEMETRY_ENABLED = False # Must remain False
```

### Custom Processing Policies

The application supports customizable scrubbing intensity and retention periods through the settings interface.

---

## 📊 Advanced Features

### Batch Processing System
- **Concurrent File Handling**: Process multiple files simultaneously
- **Progress Tracking**: Real-time progress indicators with ETA calculations
- **Error Resilience**: Continues processing despite individual file failures
- **Resource Management**: Controlled concurrency to prevent system overload

### Privacy Reporting
- **Risk Assessment**: Quantified privacy scores (0-100)
- **Before/After Comparisons**: Visual improvement metrics
- **Detailed Analysis**: Comprehensive metadata breakdown
- **Verification Reports**: Proof of sanitization completeness

### Preset Management
- **Configuration Templates**: Save and reuse processing settings
- **Custom Workflows**: Tailored processing policies
- **Quick Access**: One-click application of saved configurations
- **Team Sharing**: Standardize processing across organizations

---

## 🛡️ Security Model

### Operational Security (OPSEC)

✅ **Local Isolation** - All processing occurs strictly on your machine  
✅ **Volatile Processing** - Files are wiped automatically after processing  
✅ **No External Calls** - Zero network connections to external services  
✅ **Input Validation** - Comprehensive file type and size checks  
✅ **Secure Deletion** - Automatic cleanup with secure erase options  

### Threat Model

MetaClean Pro is designed for:
- ✅ Authorized privacy protection
- ✅ Corporate data sanitization
- ✅ Personal document cleaning
- ✅ Pre-publication file preparation

**Not intended for:**
- ❌ Circumventing legitimate security measures
- ❌ Tampering with legal documents
- ❌ Violating terms of service agreements

### Data Handling Policy

- **No Data Collection**: Zero telemetry, logging, or tracking
- **No Cloud Processing**: 100% local computation
- **Automatic Cleanup**: Temp files deleted after 1 hour (configurable)
- **Secure Wiping**: Overwrite options for sensitive data

See [SECURITY.md](docs/SECURITY.md) for more details.

---

## 📈 Roadmap

### Version 2.0 (Planned)
- [ ] Advanced steganalysis algorithms
- [ ] Machine learning-based threat detection
- [ ] Integration with threat intelligence feeds
- [ ] Enhanced reporting with visualization
- [ ] Multi-language support

### Version 3.0 (Future)
- [ ] Distributed processing capabilities
- [ ] API rate limiting and quotas
- [ ] Enterprise deployment tools
- [ ] Advanced audit logging
- [ ] Compliance reporting formats

---

## 🤝 Contributing

We welcome contributions to improve MetaClean Pro!

### Development Setup
```bash
# Fork and clone
git clone https://github.com/your-username/metaclean-pro.git
cd metaclean-pro

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn backend.main:app --reload
```

---

## ⚠️ Disclaimer

**MetaClean Pro is a privacy protection tool created for legitimate use only.**

- **Authorized Use Only**: The authors are not responsible for misuse.
- **Legal Compliance**: Ensure compliance with all applicable laws.
- **Data Ownership**: Only process files you own or have permission to process.
- **Due Diligence**: Test thoroughly before using with critical data.

**Use responsibly and ethically.**

## Troubleshooting

- **Upload failed?** Check file size limit (default 50MB).
- **Analysis error?** Ensure file is not password protected.
- **Server won't start?** Verify Python 3.11+ is installed and dependencies are met.
- **Virtual environment?** Use `python -m venv venv` to create and activate it.
- **Permission error?** Check directory permissions for storage folders.

---

## 🌐 Let's Connect!

<div align="center">

[![Email](https://img.shields.io/badge/Email-red?style=for-the-badge&logo=gmail&logoColor=white)](mailto:mhaseebraja2006@gmail.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-blue?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mhaseeb211/)
[![GitHub](https://img.shields.io/badge/GitHub-black?style=for-the-badge&logo=github&logoColor=white)](https://github.com/MH4S33B)
[![Medium](https://img.shields.io/badge/Medium-000000?style=for-the-badge&logo=medium&logoColor=white)](https://mh4s33b.medium.com/)


<div align="center"
