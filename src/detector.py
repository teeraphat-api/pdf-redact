import re

class PIIDetector:
    """
    Detects sensitive information patterns in text.
    """
    def __init__(self, keep_list=None):
        self.keep_list = [item.strip().lower() for item in (keep_list or [])]
        
        # PII that should ALWAYS be hidden
        self.pii_patterns = {
            'account_number': r'\b\d{10,12}\b|\b\d{3}-\d{2}-\d{4}\b',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            # Matches header labels (Excluding Statement Date as requested)
            'header_pii': r'(?:PAYMENT DUE DATE|TOTAL CREDIT LINE|ACCOUNT NUMBER)[\s:]+[\d,./\sA-Z]+',
            'money': r'\b\d{1,3}(?:[,\s]\d{3})+(?:\.\d{2})?\b|\b\d+\.\d{2}\b'
        }
        
        # Transaction indicators
        self.transaction_patterns = {
            'date': r'\b\d{1,2}\s+[A-Z]{3}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b',
            # Improved money pattern to handle commas, spaces, and decimal variations
            'money': r'\b\d{1,3}(?:[,\s]\d{3})+(?:\.\d{2})?\b|\b\d+\.\d{2}\b'
        }

    def is_kept(self, text):
        if not text: return False
        clean_text = text.lower()
        # Always preserve the Statement Date for accountants
        if "statement date" in clean_text or "วันสรุปยอดบัญชี" in clean_text:
            return True
        for item in self.keep_list:
            if item in clean_text:
                return True
        return False

    def is_pii(self, text):
        for pattern in self.pii_patterns.values():
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def is_transaction_line(self, text):
        """Check if a line looks like a transaction (has date AND money)."""
        has_date = re.search(self.transaction_patterns['date'], text)
        has_money = re.search(self.transaction_patterns['money'], text)
        return bool(has_date and has_money)

    def find_pii_matches(self, text):
        matches = []
        for label, pattern in self.pii_patterns.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                matches.append((match.start(), match.end(), label))
        return matches

    def is_date(self, text):
        return bool(re.search(self.transaction_patterns['date'], text))
