"""
Credit Card Statement Parser using NLP (spaCy)
Extracts key information from PDF statements across 5 major issuers
"""

import re
import json
import pdfplumber
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path

try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    print("Warning: spaCy not installed. Some features may not work.")

# ✅ Optional OCR fallback for scanned PDFs
try:
    from pdf2image import convert_from_path
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("⚠ OCR dependencies not found (pdf2image, pytesseract). OCR fallback disabled.")


@dataclass
class StatementData:
    """Data structure for extracted statement information"""
    issuer: str
    card_holder: Optional[str] = None
    card_last_4: Optional[str] = None
    billing_cycle: Optional[str] = None
    payment_due_date: Optional[str] = None
    total_due: Optional[str] = None
    confidence_score: float = 0.0


class CreditCardParser:
    """NLP-based parser using spaCy for credit card statement extraction"""
    
    def __init__(self):
        """Initialize the parser with spaCy model"""
        self.nlp = None
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load("en_core_web_sm")
                print("✓ spaCy model loaded successfully")
            except:
                print("⚠ spaCy model not found. Run: python -m spacy download en_core_web_sm")
                print("Falling back to rule-based extraction...")

        # Bank identifiers
        self.bank_keywords = {
            'HDFC Bank': ['hdfc', 'hdfc bank'],
            'ICICI Bank': ['icici', 'icici bank'],
            'SBI Card': ['sbi', 'state bank', 'sbi card'],
            'Axis Bank': ['axis', 'axis bank'],
            'American Express': ['american express', 'amex']
        }
    
    # ===================== FIXED SECTION START =====================

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF using pdfplumber or OCR if necessary"""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            # ✅ Fallback to OCR if no text found (scanned PDF)
            if len(text.strip()) < 50 and OCR_AVAILABLE:
                print("⚠ Low text content detected. Running OCR...")
                text = self.ocr_pdf(pdf_path)
            elif len(text.strip()) < 50:
                print("⚠ PDF may be scanned. Install pytesseract + pdf2image for OCR.")
            
            return text
        except Exception as e:
            raise Exception(f"Error extracting text from PDF: {str(e)}")

    def ocr_pdf(self, pdf_path: str) -> str:
        """Run OCR for scanned PDFs"""
        full_text = ""
        try:
            pages = convert_from_path(pdf_path, dpi=300)
            for page in pages:
                full_text += pytesseract.image_to_string(page, lang='eng') + "\n"
        except Exception as e:
            print(f"OCR failed: {e}")
        return full_text

    # ===================== FIXED SECTION END =====================

    def detect_bank(self, text: str) -> str:
        """Detect which bank issued the statement"""
        text_lower = text.lower()
        for bank_name, keywords in self.bank_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return bank_name
        return "Unknown"
    
    def extract_person_name(self, text: str) -> Optional[str]:
        """Extract person name using NLP and patterns"""
        if self.nlp:
            doc = self.nlp(text[:3000])  
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    name = ent.text.strip()
                    if len(name.split()) >= 2:
                        return name.upper()
        
        # ✅ Slightly improved regex: stops at newline to avoid extra words
        patterns = [
            r'(?:Name|Card\s*Member|Card\s*Holder|Cardholder\s*Name)[:\s]*([A-Z][A-Z\s]{3,80})(?:\n|$)',
            r'Dear\s+([A-Z][A-Z\s]{3,80})(?:,|\n)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.MULTILINE)
            if match:
                name = match.group(1).strip()
                name = re.sub(r'\s*(Card|Number|Account|Statement|XXXX).*$', '', name, flags=re.IGNORECASE)
                if name and len(name.split()) >= 2:
                    return name
        return None

    def extract_card_number(self, text: str) -> Optional[str]:
        """Extract last 4 digits of card number"""
        # ✅ Added patterns for dashed, spaced, and continuous digits
        patterns = [
            r'(\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4})',
            r'(\d{16})',
            r'(?:XXXX|xxxx|\*{4}|X{4})[\s\-]*(?:XXXX|xxxx|\*{4}|X{4})[\s\-]*(?:XXXX|xxxx|\*{4}|X{4})[\s\-]*(\d{4})',
            r'ending\s*(?:in|with)\s*(\d{4})',
            r'Card\s*Number[:\s]*([0-9\-\s]{12,24})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                group = match.group(1).strip()
                last4 = re.search(r'(\d{4})$', group)
                if last4:
                    return last4.group(1)
        return None

    def extract_dates(self, text: str) -> Dict[str, Optional[str]]:
        """Extract billing cycle and due date"""
        result = {
            'billing_cycle': None,
            'payment_due_date': None
        }
        
        # ✅ Support both "-" and "to" between dates
        cycle_patterns = [
            r'(?:Statement\s*Period|Billing\s*(?:Cycle|Period)|From)[:\s]*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})\s*(?:-|to|To)\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
        ]
        
        for pattern in cycle_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result['billing_cycle'] = f"{match.group(1)} to {match.group(2)}"
                break
        
        due_patterns = [
            r'(?:Payment\s*Due\s*Date|Due\s*Date|Payment\s*Due)[:\s]*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
        ]
        
        for pattern in due_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result['payment_due_date'] = match.group(1)
                break
        
        return result

    def extract_amount(self, text: str) -> Optional[str]:
        """Extract total amount due using contextual search"""
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in ['total amount due', 'total due', 'amount payable', 'outstanding']):
                search_text = ' '.join(lines[i:min(i+3, len(lines))])
                
                # ✅ Accept ₹, Rs, INR, 'n', or '■'
                amount_patterns = [
                    r'(?:Rs\.?|INR|₹|n|■)\s*([\d,]+\.\d{2})',
                    r'([\d,]+\.\d{2})\s*(?:Rs\.?|INR|₹|n|■)?',
                ]
                
                for pattern in amount_patterns:
                    matches = re.findall(pattern, search_text)
                    for amount in matches:
                        if (',' in amount or '.' in amount) and len(amount) >= 4:
                            return amount
        return None

    # (remaining methods unchanged)

    
    def calculate_confidence(self, data: StatementData) -> float:
        """Calculate confidence score based on extracted fields"""
        fields = [data.card_holder, data.card_last_4, data.billing_cycle, 
                  data.payment_due_date, data.total_due]
        extracted = sum(1 for field in fields if field is not None)
        return (extracted / len(fields)) * 100
    
    def parse_statement(self, pdf_path: str) -> StatementData:
        """Main parsing method using NLP"""
        # Extract text
        raw_text = self.extract_text_from_pdf(pdf_path)
        
        # Detect bank
        issuer = self.detect_bank(raw_text)
        
        # Extract all fields using NLP and hybrid approach
        card_holder = self.extract_person_name(raw_text)
        card_last_4 = self.extract_card_number(raw_text)
        
        dates = self.extract_dates(raw_text)
        billing_cycle = dates['billing_cycle']
        payment_due_date = dates['payment_due_date']
        
        total_due = self.extract_amount(raw_text)
        
        # Format total due with currency
        if total_due:
            # Clean up the amount (remove commas for validation)
            clean_amount = total_due.replace(',', '')
            try:
                # Try to parse as float to validate
                float(clean_amount)
                # Format with currency symbol
                total_due = f"₹{total_due}"
            except:
                # If not a valid number, keep as is
                pass
        
        # Create result object
        result = StatementData(
            issuer=issuer,
            card_holder=card_holder,
            card_last_4=card_last_4,
            billing_cycle=billing_cycle,
            payment_due_date=payment_due_date,
            total_due=total_due
        )
        
        result.confidence_score = self.calculate_confidence(result)
        
        return result
    
    def parse_multiple(self, pdf_paths: List[str]) -> List[StatementData]:
        """Parse multiple PDF statements"""
        results = []
        for path in pdf_paths:
            try:
                result = self.parse_statement(path)
                results.append(result)
            except Exception as e:
                print(f"Error parsing {path}: {str(e)}")
                results.append(StatementData(
                    issuer="Error",
                    confidence_score=0.0
                ))
        return results
    
    def export_to_json(self, data: StatementData, output_path: str):
        """Export parsed data to JSON"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(asdict(data), f, indent=2, ensure_ascii=False)
    
    def export_multiple_to_json(self, data_list: List[StatementData], output_path: str):
        """Export multiple parsed statements to JSON"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump([asdict(d) for d in data_list], f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    print("Credit Card Statement Parser (NLP-Enhanced)")
    print("=" * 50)
    print("\nUsing Natural Language Processing with spaCy")
    print("\nTo use this parser:")
    print("1. Install spaCy model: python -m spacy download en_core_web_sm")
    print("2. Import: from parser import CreditCardParser")
    print("3. Create instance: parser = CreditCardParser()")
    print("4. Parse PDF: result = parser.parse_statement('your_file.pdf')")
    print("\nOr run the Streamlit app: streamlit run app.py")
    print("=" * 50)