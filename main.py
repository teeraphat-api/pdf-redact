import argparse
import os
import json
import sys
import glob
import gc
import shutil
import subprocess
from src.engine import PDFEngine
from src.detector import PIIDetector

# Late import fitz
def get_fitz():
    import fitz
    return fitz

def resolve_inputs(input_paths):
    """
    Expands input paths: if a path is a directory, it finds all .pdf files inside.
    """
    resolved = []
    if not input_paths:
        return []

    for path in input_paths:
        if os.path.isdir(path):
            pattern = os.path.join(path, "*.pdf")
            resolved.extend(glob.glob(pattern))
        elif os.path.isfile(path):
            if path.lower().endswith(".pdf"):
                resolved.append(path)
            else:
                print(f"Warning: Skipping non-PDF file: {path}")
        else:
            print(f"Warning: Path not found: {path}")
    return sorted(list(set(resolved)))

def main():
    parser = argparse.ArgumentParser(description="PDF Processor: Redact, join, and manage PDFs.")
    # Making inputs optional in parser but mandatory in logic to support subprocesses
    parser.add_argument("inputs", nargs="*", help="Path to input PDF files or folders")
    parser.add_argument("-o", "--output", help="Path to output file", default=None)
    parser.add_argument("-k", "--keep", help="Path to JSON file containing strings to keep", default=None)
    parser.add_argument("-kl", "--keep-list", help="Comma-separated list of strings to keep", default=None)
    parser.add_argument("--ocr", action="store_true", help="Force OCR processing")
    parser.add_argument("--join", action="store_true", help="Join all input PDFs into a single output file")
    parser.add_argument("--redact-all", action="store_true", help="Redact all transaction lines except those in the keep list (Privacy Mode)")
    parser.add_argument("-p", "--password", help="Password for encrypted PDF files", default=None)

    # Internal flag for subprocess isolation
    parser.add_argument("--internal-process-page", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--input-file", help=argparse.SUPPRESS)
    parser.add_argument("--page-num", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--output-file", help=argparse.SUPPRESS)

    args = parser.parse_args()

    def open_pdf(fitz, path, password=None):
        doc = fitz.open(path)
        if doc.is_encrypted:
            if not password:
                print(f"Error: '{path}' is password-protected. Use -p/--password.")
                sys.exit(1)
            if not doc.authenticate(password):
                print(f"Error: Wrong password for '{path}'.")
                sys.exit(1)
        return doc

    # --- INTERNAL SUBPROCESS MODE ---
    if args.internal_process_page:
        fitz = get_fitz()
        keep_list = []
        if args.keep:
            with open(args.keep, "r") as f:
                keep_list = json.load(f)
        if args.keep_list:
            cli_items = [item.strip() for item in args.keep_list.split(",") if item.strip()]
            keep_list.extend(cli_items)

        detector = PIIDetector(keep_list=keep_list)

        src_doc = open_pdf(fitz, args.input_file, args.password)
        temp_doc = fitz.open()
        temp_doc.insert_pdf(src_doc, from_page=args.page_num, to_page=args.page_num)
        src_doc.close()
        
        engine = PDFEngine(detector=detector)
        engine.doc = temp_doc
        engine.redact_page(0, use_ocr=args.ocr, inverse=args.redact_all)
        engine.sanitize_and_save(args.output_file)
        sys.exit(0)

    # --- MAIN ENTRY POINT ---
    input_files = resolve_inputs(args.inputs)
    if not input_files:
        print("Error: No PDF files found to process.")
        sys.exit(1)

    temp_dir = "temp_processing"
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    os.makedirs(temp_dir)

    try:
        if args.join:
            fitz = get_fitz()
            if args.output is None:
                args.output = "output.pdf"
            
            print(f"Starting isolated join processing for {len(input_files)} files...")
            all_page_files = []
            page_counter = 0
            
            for input_path in input_files:
                doc = open_pdf(fitz, input_path, args.password)
                num_pages = len(doc)
                doc.close()

                print(f"Processing {input_path} ({num_pages} pages)...")
                for i in range(num_pages):
                    print(f"  Page {i+1}/{num_pages}...")
                    page_filename = os.path.join(temp_dir, f"page_{page_counter:04d}.pdf")

                    cmd = [
                        sys.executable, sys.argv[0],
                        "--internal-process-page",
                        "--input-file", input_path,
                        "--page-num", str(i),
                        "--output-file", page_filename
                    ]
                    if args.keep: cmd += ["--keep", args.keep]
                    if args.keep_list: cmd += ["--keep-list", args.keep_list]
                    if args.ocr: cmd += ["--ocr"]
                    if args.redact_all: cmd += ["--redact-all"]
                    if args.password: cmd += ["--password", args.password]
                    
                    env = os.environ.copy()
                    env["MALLOC_CHECK_"] = "0"
                    
                    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
                    if result.returncode == 0:
                        all_page_files.append(page_filename)
                        page_counter += 1
                    else:
                        print(f"    Error on page {i+1}: {result.stderr}")
            
            print(f"Merging {len(all_page_files)} redacted pages...")
            final_doc = fitz.open()
            for page_file in all_page_files:
                p_doc = fitz.open(page_file)
                final_doc.insert_pdf(p_doc)
                p_doc.close()
            
            final_doc.save(args.output, garbage=3, deflate=True)
            final_doc.close()
            print(f"Done! Saved to: {args.output}")
        else:
            fitz = get_fitz()
            for input_path in input_files:
                output_path = args.output
                if output_path is None or os.path.isdir(output_path):
                    filename, ext = os.path.splitext(os.path.basename(input_path))
                    dir_path = output_path if output_path else os.path.dirname(input_path)
                    output_path = os.path.join(dir_path, f"{filename}_processed{ext}")

                print(f"Processing {input_path} isolated...")
                doc = open_pdf(fitz, input_path, args.password)
                num_pages = len(doc)
                doc.close()

                temp_page_files = []
                for i in range(num_pages):
                    page_filename = os.path.join(temp_dir, f"batch_page_{i:04d}.pdf")
                    cmd = [
                        sys.executable, sys.argv[0],
                        "--internal-process-page",
                        "--input-file", input_path,
                        "--page-num", str(i),
                        "--output-file", page_filename
                    ]
                    if args.keep: cmd += ["--keep", args.keep]
                    if args.keep_list: cmd += ["--keep-list", args.keep_list]
                    if args.ocr: cmd += ["--ocr"]
                    if args.redact_all: cmd += ["--redact-all"]
                    if args.password: cmd += ["--password", args.password]
                    
                    env = os.environ.copy()
                    env["MALLOC_CHECK_"] = "0"
                    
                    if subprocess.run(cmd, env=env).returncode == 0:
                        temp_page_files.append(page_filename)
                
                final_doc = fitz.open()
                for pf in temp_page_files:
                    p_doc = fitz.open(pf)
                    final_doc.insert_pdf(p_doc)
                    p_doc.close()
                final_doc.save(output_path, garbage=3, deflate=True)
                final_doc.close()
                for pf in temp_page_files: os.remove(pf)
                print(f"Done! Saved to: {output_path}")

    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

if __name__ == "__main__":
    main()
