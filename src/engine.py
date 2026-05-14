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
        TOLERANCE = 8
        all_rows_data = defaultdict(lambda: {"text": "", "items": []})

        # 1. Gather words into y_key buckets (used for PII detection on personal section)
        words = page.get_text("words")
        for w in words:
            y_key = int(w[1] / TOLERANCE) * TOLERANCE
            all_rows_data[y_key]["text"] += " " + w[4]
            all_rows_data[y_key]["items"].append({"rect": fitz.Rect(w[:4]), "text": w[4]})

        if use_ocr:
            Image, pytesseract = get_ocr()
            if Image and pytesseract:
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_data = pytesseract.image_to_data(img, lang='eng+tha', output_type=pytesseract.Output.DICT)
                for i in range(len(ocr_data['text'])):
                    text = ocr_data['text'][i].strip()
                    if text:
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

        # 2. Build native lines once — used by both transaction and PII passes.
        #    PyMuPDF groups words into lines correctly, avoiding bucket boundary splits.
        word_rects = [(fitz.Rect(w[:4]), w[4]) for w in words]

        native_lines = []
        for block in page.get_text("dict").get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                native_lines.append({"bbox": line["bbox"], "items": [], "text": ""})

        for (rect, text) in word_rects:
            y_mid = (rect.y0 + rect.y1) / 2
            for nl in native_lines:
                if nl["bbox"][1] - 1 <= y_mid <= nl["bbox"][3] + 1:
                    nl["items"].append({"rect": rect, "text": text})
                    nl["text"] += " " + text
                    break

        # Which y_keys belong to a kept native line — used by PII pass to skip
        # buckets that split off from a kept row (e.g. amount column lands in
        # a different bucket than the merchant name).
        preserved_y_keys = set()
        for nl in native_lines:
            if self.detector.is_kept(nl["text"].strip()):
                ly0, ly1 = nl["bbox"][1], nl["bbox"][3]
                for y_key, data in all_rows_data.items():
                    for item in data["items"]:
                        y_mid = (item["rect"].y0 + item["rect"].y1) / 2
                        if ly0 - 1 <= y_mid <= ly1 + 1:
                            preserved_y_keys.add(y_key)
                            break

        # 3. Transaction redaction (inverse mode only).
        if inverse:
            for nl in native_lines:
                line_text = nl["text"].strip()
                if not line_text:
                    continue
                if self.detector.is_transaction_line(line_text) and not self.detector.is_kept(line_text):
                    blocks = self._merge_row_rects(nl["items"], spare_dates=True)
                    for b in blocks:
                        if not b["is_date"]:
                            page.add_redact_annot(b["rect"], fill=(0, 0, 0))

        # 4. PII redaction — whole document, skips kept rows (by native-line membership).
        for y_key in sorted(all_rows_data.keys()):
            if y_key in preserved_y_keys:
                continue
            data = all_rows_data[y_key]
            row_text = data["text"].strip()
            pii_matches = self.detector.find_pii_matches(row_text)
            if pii_matches:
                blocks = self._merge_row_rects(data["items"], spare_dates=False)
                for b in blocks:
                    block_text = page.get_text("text", clip=b["rect"]).strip()
                    if self.detector.is_pii(block_text):
                        page.add_redact_annot(b["rect"], fill=(0, 0, 0))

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
