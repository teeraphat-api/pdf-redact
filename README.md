# PDF Redact

A professional, modular PDF redaction and processing toolkit. Designed to handle bank statements, PII (Personally Identifiable Information), and transaction masking with high stability.

## Features

- **Redaction**: surgical black-box coverage of sensitive text.
- **Transaction Redaction (`-t`/`--redact-transactions`)**: Black out lines that look like financial transactions, except items in your "Keep List."
- **Encrypted PDF Support**: Open password-protected PDFs with `-p`/`--password`.
- **Modular PDF Joining**: Combine multiple PDF documents before processing.
- **Incremental Processing**: Page-by-page isolation for 100% stability on large files.
- **OCR Integration**: Tesseract OCR runs by default for accurate text detection on all documents.
- **CLI**: Run with `python main.py` from the project root (or install as `pdf-redact`).

## Prerequisites

For a fresh Linux system (Ubuntu/Debian), install the necessary system dependencies:

```bash
# Update package list and install Python 3, venv, and pip
sudo apt update
sudo apt install python3 python3-venv python3-pip

# Install Tesseract OCR (required)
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

3. **Install dependencies** (with the venv still active):
```bash
pip install -r requirements.txt
```

Run the tool from the project root:

```bash
python main.py --help
```

Without activating the venv, use the venv Python directly:

```bash
.venv/bin/python main.py --help
```

**Optional:** install a `pdf-redact` command (requires an active venv):

```bash
pip install -e .
pdf-redact --help
```

## Usage

The tool now has **Smart Defaults**:
- It defaults to `output.pdf` when using the `--join` flag.

### Examples:

**1. Redact transactions on a folder:**
```bash
python main.py ./inputs/ --join -t -kl "Google One,GITHUB"
```

**2. Process specific files individually:**
```bash
python main.py bank_statement.pdf -k keep_list.json
```

**3. Process a password-protected PDF:**
```bash
python main.py locked.pdf -p mypassword
```

**4. Redact transactions from an encrypted PDF:**
```bash
python main.py locked.pdf -p mypassword --t -kl "Google One,GITHUB"
```

## Modular Architecture

The project is structured for future expansion:
- `main.py`: CLI entry point.
- `src/engine.py`: The core `PDFEngine` for document manipulation.
- `src/detector.py`: The `PIIDetector` containing regex patterns for sensitive data.

## Future Plans
- Metadata editing module.
- PDF watermarking.
# pdf-redact
