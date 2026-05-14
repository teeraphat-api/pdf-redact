# PDF Redact

A professional, modular PDF redaction and processing toolkit. Designed to handle bank statements, PII (Personally Identifiable Information), and transaction masking with high stability.

## Features

- **Redaction**: surgical black-box coverage of sensitive text.
- **Privacy Mode (`--redact-all`)**: Black out all transactions except for items in your "Keep List."
- **Modular PDF Joining**: Combine multiple PDF documents before processing.
- **Incremental Processing**: Page-by-page isolation for 100% stability on large files.
- **OCR Integration**: Tesseract support for scanned documents.
- **System Command**: Can be installed as a local terminal command.

## Prerequisites

For a fresh Linux system (Ubuntu/Debian), install the necessary system dependencies:

```bash
# Update package list and install Python 3, venv, and pip
sudo apt update
sudo apt install python3 python3-venv python3-pip

# Install Tesseract OCR (required for the --ocr feature)
sudo apt install tesseract-ocr tesseract-ocr-tha
```

## Setup

1. **Clone the repository**:
```bash
git clone <your-repo-url>
cd pdf-redact
```

2. **Create a virtual environment** (using `python3.12`):
```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

## Installation

Make the tool available as a system command (run this once):
```bash
.venv/bin/pip install -e .
```

After installing, you can just run `pdf-redact` from anywhere!

## Usage

The tool now has **Smart Defaults**:
- It defaults to `output.pdf` when using the `--join` flag.

### Examples:

**1. Privacy Redaction on a folder:**
```bash
pdf-redact ./inputs/ --join --redact-all --ocr -kl "Google One,GITHUB"
```

**2. Process specific files individually:**
```bash
pdf-redact bank_statement.pdf -k keep_list.json
```

## Modular Architecture

The project is structured for future expansion:
- `main.py`: CLI entry point.
- `src/engine.py`: The core `PDFEngine` for document manipulation.
- `src/detector.py`: The `PIIDetector` containing regex patterns for sensitive data.

## Future Plans
- Metadata editing module.
- PDF watermarking.
- Password protection and encryption.
# pdf-redact
