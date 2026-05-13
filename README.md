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

- Python 3.12+
- Tesseract OCR (`sudo apt install tesseract-ocr tesseract-ocr-tha`)

## Setup

1. **Clone the repository** (if not already done).
2. **Create a virtual environment**:
```bash
python -m venv .venv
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
