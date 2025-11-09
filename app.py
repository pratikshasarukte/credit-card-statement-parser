"""
Streamlit Web Application for Credit Card Statement Parser
"""

import streamlit as st
import pandas as pd
import json
import sys
import os
from pathlib import Path
import tempfile
from dataclasses import asdict

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from parser import CreditCardParser, StatementData
except ImportError as e:
    st.error(f"Error importing parser: {str(e)}")
    st.info("Make sure parser.py is in the same folder as app.py")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Credit Card Statement Parser",
    page_icon="💳",
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .sub-header {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    if 'parsed_results' not in st.session_state:
        st.session_state.parsed_results = []
    if 'parser' not in st.session_state:
        st.session_state.parser = CreditCardParser()

def display_result(result: StatementData, index: int = 0):
    """Display parsed result in a nice format"""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### 🏦 Issuer")
        st.info(result.issuer)
        
        st.markdown("### 👤 Cardholder")
        st.info(result.card_holder or "Not found")
    
    with col2:
        st.markdown("### 💳 Card Last 4 Digits")
        st.info(f"**** {result.card_last_4}" if result.card_last_4 else "Not found")
        
        st.markdown("### 📅 Billing Cycle")
        st.info(result.billing_cycle or "Not found")
    
    with col3:
        st.markdown("### 📆 Payment Due Date")
        st.info(result.payment_due_date or "Not found")
        
        st.markdown("### 💰 Total Due")
        st.info(result.total_due or "Not found")
    
    # Confidence score
    confidence_color = "green" if result.confidence_score >= 80 else "orange" if result.confidence_score >= 50 else "red"
    st.markdown(f"**Confidence Score:** :{confidence_color}[{result.confidence_score:.1f}%]")
    
    # JSON output
    with st.expander("📄 View JSON Output"):
        st.json(asdict(result))

def main():
    initialize_session_state()
    
    # Header
    st.markdown('<div class="main-header">💳 Credit Card Statement Parser </div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Using Natural Language Processing to extract information from statements</div>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("ℹ️ About")
        st.write("""
        This parser extracts:
        - Issuer name
        - Cardholder name
        - Card last 4 digits
        - Billing cycle
        - Payment due date
        - Total amount due
        """)
        
        st.header("🏦 Supported Banks")
        banks = ["HDFC Bank", "ICICI Bank", "SBI Card", "Axis Bank", "American Express"]
        for bank in banks:
            st.write(f"✓ {bank}")
        
        st.markdown("---")
        
        # Master CSV info
        st.header("📁 All Statements")
        csv_file = Path("all_statements.csv")
        if csv_file.exists():
            df_all = pd.read_csv(csv_file)
            st.metric("Total Records", len(df_all))
            
            # Download master CSV
            csv_all = df_all.to_csv(index=False)
            st.download_button(
                "⬇️ Download All",
                csv_all,
                file_name="all_statements.csv",
                mime="text/csv",
                use_container_width=True
            )
            
            # View all records
            with st.expander("👁️ View All Records"):
                st.dataframe(df_all, use_container_width=True)
            
            # Clear all records button
            if st.button("🗑️ Clear All", use_container_width=True):
                if st.button("⚠️ Confirm Delete", use_container_width=True):
                    csv_file.unlink()
                    st.rerun()
        else:
            st.info("No records yet. Parse a statement to start!")
    
    # Main content
    tab1, tab2, tab3 = st.tabs(["📤 Upload & Parse", "📊 Batch Processing", "📖 Documentation"])
    
    with tab1:
        st.header("Upload Credit Card Statement")
        
        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=['pdf'],
            help="Upload a credit card statement PDF from supported issuers",
            key="single_uploader"
        )
        
        if uploaded_file:
            if st.button("🔍 Parse Statement", type="primary", use_container_width=True):
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    tmp_file.write(uploaded_file.read())
                    tmp_path = tmp_file.name
                
                with st.spinner("Parsing statement..."):
                    try:
                        result = st.session_state.parser.parse_statement(tmp_path)
                        
                        # Save to master CSV file immediately after parsing
                        csv_file = Path("all_statements.csv")
                        df_new = pd.DataFrame([asdict(result)])
                        
                        if csv_file.exists():
                            # Read existing data
                            df_existing = pd.read_csv(csv_file)
                            # Append new data
                            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
                            # Save combined data
                            df_combined.to_csv(csv_file, index=False)
                        else:
                            # Create new file
                            df_new.to_csv(csv_file, index=False)
                        
                        # Store result in session state
                        st.session_state.parsed_results.append(result)
                        st.success("✅ Statement parsed successfully!")
                        
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
                    finally:
                        # Clean up temp file
                        try:
                            os.unlink(tmp_path)
                        except:
                            pass
            
            # Display results
            if st.session_state.parsed_results:
                st.markdown("---")
                st.header("📋 Extracted Information")
                
                latest_result = st.session_state.parsed_results[-1]
                display_result(latest_result)
                
                # Show CSV info
                csv_file = Path("all_statements.csv")
                if csv_file.exists():
                    df_all = pd.read_csv(csv_file)
                    st.success(f"✅ Saved to all_statements.csv (Total records: {len(df_all)})")
                
                # Download buttons
                col1, col2 = st.columns(2)
                with col1:
                    json_str = json.dumps(asdict(latest_result), indent=2)
                    st.download_button(
                        "⬇️ Download This Statement (JSON)",
                        json_str,
                        file_name=f"statement_{latest_result.issuer}_{latest_result.card_last_4 or 'unknown'}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                
                with col2:
                    csv = pd.DataFrame([asdict(latest_result)]).to_csv(index=False)
                    st.download_button(
                        "⬇️ Download This Statement (CSV)",
                        csv,
                        file_name=f"statement_{latest_result.issuer}_{latest_result.card_last_4 or 'unknown'}.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
    
    with tab2:
        st.header("Batch Processing")
        st.write("Upload multiple PDF statements for batch processing")
        
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=['pdf'],
            accept_multiple_files=True,
            help="Upload multiple credit card statements"
        )
        
        if uploaded_files:
            if st.button("🔍 Parse All Statements", type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                results = []
                for idx, file in enumerate(uploaded_files):
                    status_text.text(f"Processing {file.name}...")
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                        tmp_file.write(file.read())
                        tmp_path = tmp_file.name
                    
                    try:
                        result = st.session_state.parser.parse_statement(tmp_path)
                        results.append(result)
                    except Exception as e:
                        st.error(f"Error processing {file.name}: {str(e)}")
                    finally:
                        try:
                            os.unlink(tmp_path)
                        except:
                            pass
                    
                    progress_bar.progress((idx + 1) / len(uploaded_files))
                
                status_text.text("✅ All files processed!")
                
                # Display results in a table
                if results:
                    st.markdown("---")
                    st.header("📊 Batch Results")
                    
                    df = pd.DataFrame([asdict(r) for r in results])
                    st.dataframe(df, use_container_width=True)
                    
                    # Download batch results
                    col1, col2 = st.columns(2)
                    with col1:
                        json_str = json.dumps([asdict(r) for r in results], indent=2)
                        st.download_button(
                            "⬇️ Download All (JSON)",
                            json_str,
                            file_name="batch_results.json",
                            mime="application/json"
                        )
                    
                    with col2:
                        csv = df.to_csv(index=False)
                        st.download_button(
                            "⬇️ Download All (CSV)",
                            csv,
                            file_name="batch_results.csv",
                            mime="text/csv"
                        )
                    
                    # Statistics
                    st.markdown("---")
                    st.header("📈 Statistics")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Processed", len(results))
                    with col2:
                        avg_confidence = sum(r.confidence_score for r in results) / len(results)
                        st.metric("Avg Confidence", f"{avg_confidence:.1f}%")
                    with col3:
                        successful = sum(1 for r in results if r.confidence_score >= 80)
                        st.metric("High Confidence", successful)
                    with col4:
                        issuers = len(set(r.issuer for r in results))
                        st.metric("Unique Issuers", issuers)
    
    with tab3:
        st.header("📖 Documentation")
        
        st.markdown("""
        ### How It Works
        
        The Credit Card Statement Parser uses a hybrid approach combining:
        1. **PDF Text Extraction**: Uses pdfplumber to extract text from PDF files
        2. **Bank Detection**: Identifies the issuer using keyword matching
        3. **Pattern Matching**: Uses bank-specific regex patterns to extract fields
        4. **Data Validation**: Calculates confidence scores based on extracted fields
        
        ### Supported Data Points
        
        - **Issuer**: Credit card issuing bank (HDFC, ICICI, SBI, Axis, Amex)
        - **Cardholder Name**: Name of the credit card holder
        - **Card Last 4 Digits**: Last 4 digits of the card number
        - **Billing Cycle**: Statement period (start and end dates)
        - **Payment Due Date**: Date by which payment must be made
        - **Total Amount Due**: Outstanding balance to be paid
        
        ### Usage Tips
        
        1. **File Quality**: Ensure PDFs are not password-protected or scanned images
        2. **Supported Formats**: Standard statement formats from the 5 supported banks
        3. **Confidence Score**: Above 80% indicates high accuracy extraction
        4. **Batch Processing**: Process multiple statements at once for efficiency
        
        ### Technical Details
        
        - **Language**: Python 3.8+
        - **Key Libraries**: pdfplumber, pandas, streamlit
        - **Pattern Engine**: Regex-based with bank-specific rules
        - **Export Formats**: JSON, CSV
        """)

if __name__ == "__main__":
    main()