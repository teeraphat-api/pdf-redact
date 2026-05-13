import os
import io
import gc
import re
from collections import defaultdict

def get_fitz():
    import fitz
    return fitz

def get_ocr():
    try:
        from PIL import Image
        import pytesseract
        return Image, pytesseract
    except ImportError:
        return None, None

class PDFEngine:
    def __init__(self, input_path=None, detector=None):
        self.detector = detector
        fitz = get_fitz()
        if input_path:
            self.doc = fitz.open(input_path)
        else:
            self.doc = fitz.open()

    def merge(self, other_doc):
        self.doc.insert_pdf(other_doc)

    def _merge_row_rects(self, rects_with_text, spare_dates=False):
        """
        Groups words into clean horizontal blocks.
        If spare_dates is True, it keeps date-like words separate and unredacted.
        """
        if not rects_with_text: return []
        
        # Sort by horizontal position
        sorted_items = sorted(rects_with_text, key=lambda x: x["rect"].x0)
        merged_blocks = []
        
        if not sorted_items: return []
        
        curr_block = sorted_items[0]["rect"]
        curr_is_date = self.detector.is_date(sorted_items[0]["text"])
        
        for i in range(1, len(sorted_items)):
            item = sorted_items[i]
            rect = item["rect"]
            is_date = self.detector.is_date(item["text"])
            
            # If both are same type (both dates or both non-dates) and close, merge them
            if is_date == curr_is_date and rect.x0 <= curr_block.x1 + 15:
                curr_block |= rect
            else:
                merged_blocks.append({"rect": curr_block, "is_date": curr_is_date})
                curr_block = rect
                curr_is_date = is_date
        
        merged_blocks.append({"rect": curr_block, "is_date": curr_is_date})
        return merged_blocks

    def redact_page(self, page_num, use_ocr=False, inverse=False):
        fitz = get_fitz()
        page = self.doc[page_num]
        TOLERANCE = 8 # Slightly larger tolerance for better row grouping
        all_rows_data = defaultdict(lambda: {"text": "", "items": []})
        
        # 1. Gather text
        words = page.get_text("words")
        for w in words:
            y_key = int(w[1] / TOLERANCE) * TOLERANCE
            all_rows_data[y_key]["text"] += " " + w[4]
            all_rows_data[y_key]["items"].append({"rect": fitz.Rect(w[:4]), "text": w[4]})
            
        if use_ocr:
            Image, pytesseract = get_ocr()
            if Image and pytesseract:
                # Use 150 DPI (Matrix 2.08) for better coordinate accuracy
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_data = pytesseract.image_to_data(img, lang='eng+tha', output_type=pytesseract.Output.DICT)
                for i in range(len(ocr_data['text'])):
                    text = ocr_data['text'][i].strip()
                    if text:
                        # Scale coordinates back to PDF space
                        x = ocr_data['left'][i] / 2.0
                        y = ocr_data['top'][i] / 2.0
                        w_px = ocr_data['width'][i] / 2.0
                        h_px = ocr_data['height'][i] / 2.0
                        y_key = int(y / TOLERANCE) * TOLERANCE
                        rect = fitz.Rect(x, y, x + w_px, y + h_px)
                        all_rows_data[y_key]["text"] += " " + text
                        all_rows_data[y_key]["items"].append({"rect": rect, "text": text})
                img.close()
                del img
                del pix
                gc.collect()

        # 2. Process Rows
        for y_key in sorted(all_rows_data.keys()):
            data = all_rows_data[y_key]
            row_text = data["text"].strip()
            is_preserved = self.detector.is_kept(row_text)
            
            # Merge items into blocks for cleaner redaction
            blocks = self._merge_row_rects(data["items"], spare_dates=inverse)
            
            if inverse:
                if self.detector.is_transaction_line(row_text) and not is_preserved:
                    for block in blocks:
                        if not block["is_date"]:
                            page.add_redact_annot(block["rect"], fill=(0, 0, 0))
            
            if not is_preserved:
                # Surgical PII redaction
                pii_matches = self.detector.find_pii_matches(row_text)
                if pii_matches:
                    for block in blocks:
                        # If block text contains any PII pattern
                        block_text = page.get_text("text", clip=block["rect"]).strip()
                        if self.detector.is_pii(block_text) or self.detector.is_pii(row_text):
                             # To avoid over-redacting the whole row in non-inverse mode, 
                             # we only redact blocks that actually contain sensitive bits
                             if self.detector.is_pii(block_text):
                                 page.add_redact_annot(block["rect"], fill=(0, 0, 0))
                             elif inverse: # In inverse mode, we are already redacting most things
                                 pass 

        page.apply_redactions(images=2)
        gc.collect()

    def process_all(self, use_ocr=False, inverse=False):
        for i in range(len(self.doc)):
            print(f"Processing page {i+1}/{len(self.doc)}...")
            self.redact_page(i, use_ocr=use_ocr, inverse=inverse)

    def sanitize_and_save(self, output_path):
        self.doc.set_metadata({})
        self.doc.save(output_path, garbage=3, deflate=True)
        self.close()

    def close(self):
        if hasattr(self, 'doc') and self.doc:
            try: self.doc.close()
            except: pass
            del self.doc
            gc.collect()

    def is_scanned(self):
        text_content = ""
        for page in self.doc:
            text_content += page.get_text()
        return len(text_content.strip()) < 100
