"""
Simple script to clear the all_statements.csv file
Run this to start fresh
"""

import os
from pathlib import Path

csv_file = Path("all_statements.csv")

if csv_file.exists():
    csv_file.unlink()
    print("✅ all_statements.csv deleted successfully!")
    print("   You can now start fresh with clean data.")
else:
    print("ℹ️  No all_statements.csv file found.")
    print("   Nothing to delete.")

print("\nRun 'streamlit run app.py' to start the app.")
