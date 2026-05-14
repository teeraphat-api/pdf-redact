# Agent Instructions: PDF Redact (Bank Mask)

> [!IMPORTANT]
> This document is the "Source of Truth" for any AI agent working on this repository. Always adhere to the security requirements and architectural patterns defined here.

## 1. Project Overview
The **Bank Mask** project is a security-focused tool designed to redact sensitive information from PDF bank statements while preserving specific line items necessary for accounting. The primary goal is to ensure data privacy (PII protection) before document sharing.

## 2. Technical Stack
* **Language:** Python 3.10+
* **Core Library:** `PyMuPDF` (fitz) - Selected for its ability to perform "True Redaction" (removing underlying text objects, not just overlaying graphics).
* **OCR Engine:** `Tesseract OCR` (via `pytesseract`) - For processing scanned image-based PDFs.
* **Data Processing:** `Pandas` - To manage transaction logic and filtering.
* **Pattern Matching:** `re` (Regex) - For identifying PII like account numbers, IBANs, and addresses.

## 3. System Architecture & Workflow

[Image of a flowchart showing PDF input, text extraction/OCR, logic-based filtering, redaction application, and sanitized PDF output]

### 3.1 Step 1: Ingestion & Layer Analysis
* The system accepts a PDF input.
* It determines if the PDF is "Searchable" (text-based) or "Image-based."
* If image-based, the system triggers the OCR pipeline to generate a hidden text layer for coordinate mapping.

### 3.2 Step 2: Content Identification
* **PII Detection:** Use Regex to find common sensitive patterns (Account Names, Social Security Numbers, Physical Addresses).
* **Transaction Logic:** Identify the table structure.
* **Filtering:** Compare each line against a 'Keep List' (e.g., specific dates, specific vendors, or transaction amounts).

### 3.3 Step 3: Redaction Mapping
* For every sensitive item found, the system calculates the bounding box (rect) coordinates $(x0, y0, x1, y1)$.
* A `Redact Annotation` is created at these coordinates.

### 3.4 Step 4: Final Sanitization
* **Apply Redactions:** The text and images under the annotations are physically deleted.
* **Clean Save:** The PDF is saved using the `garbage=4` and `deflate=True` flags in PyMuPDF to remove metadata and residual data fragments.

## 4. Key Security Requirements (Handoff Priorities)
* **True Erasure:** No "hidden" text should remain in the document objects.
* **Metadata Scrubbing:** Author name, creation date, and software tags must be stripped.
* **Local Processing:** The tool must run locally/on-prem; bank statements must never be sent to a third-party API unless encrypted (e.g., AWS Textract via private link).

## 5. Implementation Roadmap
1.  **Phase 1:** CLI tool for basic text-based PDF redaction.
2.  **Phase 2:** Integration of OCR for scanned documents.
3.  **Phase 3:** GUI/Web Interface for manual "check/uncheck" of rows before final export.

## 6. AI Coding Standards
*   **Type Hinting:** Always use Python 3.12+ type hints (e.g., `list[str]` instead of `List[str]`).
*   **Docstrings:** All functions must have Google-style docstrings explaining parameters and return values.
*   **Error Handling:** Use specific exceptions and provide meaningful error messages.
*   **Modularization:** Keep logic separate from the CLI entry point (`main.py`).
*   **Privacy First:** Never log sensitive data (PII) to the console or log files.
