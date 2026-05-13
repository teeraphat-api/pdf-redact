import fitz
import os
from bank_mask import main as run_redactor
import json

def create_sample_pdf(path):
    doc = fitz.open()
    page = doc.new_page()
    
    text = """
    BANK OF AMERICA - STATEMENT
    Account Holder: John Doe
    Address: 123 Main St, New York, NY
    Account Number: 1234567890
    SSN: 999-00-1111
    
    TRANSACTIONS:
    2026-05-10  Starbucks Coffee    $5.50
    2026-05-11  Amazon.com          $45.00
    2026-05-12  Rent Payment        $2000.00
    """
    
    page.insert_text((50, 50), text)
    doc.save(path)
    doc.close()

def test_redaction():
    sample_pdf = "sample_statement.pdf"
    redacted_pdf = "sample_statement_redacted.pdf"
    keep_list_path = "keep_list.json"
    
    # 1. Create sample PDF
    create_sample_pdf(sample_pdf)
    
    # 2. Create keep list
    with open(keep_list_path, "w") as f:
        json.dump(["Starbucks", "Rent"], f)
        
    # 3. Run redactor
    import sys
    sys.argv = ["bank_mask.py", sample_pdf, "-o", redacted_pdf, "-k", keep_list_path]
    run_redactor()
    
    # 4. Verify (Basic check)
    if os.path.exists(redacted_pdf):
        print("SUCCESS: Redacted PDF created.")
        
        # Open and check text
        doc = fitz.open(redacted_pdf)
        full_text = ""
        for page in doc:
            full_text += page.get_text()
        
        print("\nRedacted PDF Content (Text Layer):")
        print(full_text)
        
        # Check if PII is gone but "Starbucks" is there
        if "John Doe" not in full_text and "1234567890" not in full_text:
            print("PII seems to be redacted.")
        else:
            print("FAILURE: PII still found in text layer!")
            
        if "Starbucks" in full_text:
            print("'Keep List' item preserved.")
        else:
            print("FAILURE: 'Keep List' item redacted!")
            
        doc.close()
    else:
        print("FAILURE: Redacted PDF not created.")

if __name__ == "__main__":
    test_redaction()
