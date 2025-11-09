"""
Test script for NLP-enhanced parser
Tests if the parser can correctly extract data from Axis statement
"""

from parser import CreditCardParser
import json

def test_axis_statement():
    """Test parsing of Axis Bank statement"""
    print("=" * 60)
    print("Testing NLP-Enhanced Credit Card Parser")
    print("=" * 60)
    
    # Create parser instance
    parser = CreditCardParser()
    
    # Check if spaCy is available
    if parser.nlp:
        print("✓ spaCy model loaded successfully")
    else:
        print("⚠ spaCy not available, using fallback mode")
    
    print("\n" + "-" * 60)
    
    # Test with sample text from Axis statement
    sample_text = """
    AXIS BANK CREDIT CARD STATEMENT
    Card Member: PRATIKSHA SARUKTE
    Card Number: XXXX XXXX XXXX 4321
    Statement Period: 01/10/2025 to 31/10/2025
    Payment Due Date: 22/11/2025
    Total Amount Due: n18,730.25
    """
    
    print("Testing with sample Axis Bank statement text...")
    print("-" * 60)
    
    # Test individual extraction functions
    print("\n1. Bank Detection:")
    issuer = parser.detect_bank(sample_text)
    print(f"   Detected: {issuer}")
    
    print("\n2. Cardholder Name:")
    name = parser.extract_person_name(sample_text)
    print(f"   Extracted: {name}")
    
    print("\n3. Card Last 4 Digits:")
    card_last_4 = parser.extract_card_number(sample_text)
    print(f"   Extracted: {card_last_4}")
    
    print("\n4. Dates:")
    dates = parser.extract_dates(sample_text)
    print(f"   Billing Cycle: {dates['billing_cycle']}")
    print(f"   Due Date: {dates['payment_due_date']}")
    
    print("\n5. Total Amount:")
    amount = parser.extract_amount(sample_text)
    print(f"   Extracted: {amount}")
    
    print("\n" + "=" * 60)
    
    # Check results
    success = True
    expected = {
        'issuer': 'Axis Bank',
        'card_holder': 'PRATIKSHA SARUKTE',
        'card_last_4': '4321',
        'billing_cycle': '01/10/2025 to 31/10/2025',
        'payment_due_date': '22/11/2025',
        'total_due': '18730.25'
    }
    
    results = {
        'issuer': issuer,
        'card_holder': name,
        'card_last_4': card_last_4,
        'billing_cycle': dates['billing_cycle'],
        'payment_due_date': dates['payment_due_date'],
        'total_due': amount
    }
    
    print("\nValidation Results:")
    print("-" * 60)
    
    for field, expected_value in expected.items():
        actual_value = results[field]
        if actual_value and expected_value.lower() in str(actual_value).lower():
            print(f"✓ {field}: PASS")
        else:
            print(f"✗ {field}: FAIL (Expected: {expected_value}, Got: {actual_value})")
            success = False
    
    print("\n" + "=" * 60)
    
    if success:
        print("✅ ALL TESTS PASSED!")
        print("\nThe parser should work correctly with your Axis statement.")
    else:
        print("⚠️  SOME TESTS FAILED")
        print("\nThe parser may need adjustments for your specific format.")
    
    print("\nNext steps:")
    print("1. If tests passed: Run 'streamlit run app.py'")
    print("2. Upload your axis_statement.pdf")
    print("3. Click 'Parse Statement'")
    print("\n" + "=" * 60)

if __name__ == "__main__":
    try:
        test_axis_statement()
    except Exception as e:
        print(f"\n❌ Error running test: {str(e)}")
        print("\nMake sure you have:")
        print("1. Installed spacy: pip install spacy")
        print("2. Downloaded model: python -m spacy download en_core_web_sm")
        print("3. All other dependencies: pip install pdfplumber pandas python-dateutil")