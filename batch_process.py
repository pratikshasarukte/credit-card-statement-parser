"""
Batch Processing Script for Credit Card Statements
Processes all PDFs in a directory and generates comprehensive reports
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import List
import pandas as pd

from parser import CreditCardParser, StatementData
from dataclasses import asdict


class BatchProcessor:
    """Batch processing manager for multiple statements"""
    
    def __init__(self, output_dir: str = "output"):
        self.parser = CreditCardParser()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.results: List[StatementData] = []
        self.errors: List[dict] = []
    
    def process_directory(self, directory: str, recursive: bool = False):
        """Process all PDFs in a directory"""
        dir_path = Path(directory)
        
        if not dir_path.exists():
            print(f"❌ Error: Directory '{directory}' not found")
            return
        
        # Find all PDF files
        pattern = "**/*.pdf" if recursive else "*.pdf"
        pdf_files = list(dir_path.glob(pattern))
        
        if not pdf_files:
            print(f"⚠️  No PDF files found in '{directory}'")
            return
        
        print(f"📁 Found {len(pdf_files)} PDF file(s)")
        print("=" * 60)
        
        # Process each file
        for idx, pdf_path in enumerate(pdf_files, 1):
            self.process_single_file(pdf_path, idx, len(pdf_files))
        
        # Generate reports
        self.generate_reports()
    
    def process_single_file(self, pdf_path: Path, current: int, total: int):
        """Process a single PDF file"""
        print(f"\n[{current}/{total}] Processing: {pdf_path.name}")
        
        try:
            result = self.parser.parse_statement(str(pdf_path))
            self.results.append(result)
            
            # Display summary
            status = "✅" if result.confidence_score >= 80 else "⚠️"
            print(f"  {status} Bank: {result.issuer}")
            print(f"  📊 Confidence: {result.confidence_score:.1f}%")
            
            if result.card_holder:
                print(f"  👤 Cardholder: {result.card_holder}")
            if result.total_due:
                print(f"  💰 Amount: {result.total_due}")
            
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
            self.errors.append({
                'file': pdf_path.name,
                'error': str(e)
            })
    
    def generate_reports(self):
        """Generate comprehensive reports"""
        if not self.results and not self.errors:
            print("\n⚠️  No data to generate reports")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        print("\n" + "=" * 60)
        print("📊 GENERATING REPORTS")
        print("=" * 60)
        
        # 1. Summary Statistics
        self.print_statistics()
        
        # 2. JSON Export
        if self.results:
            json_file = self.output_dir / f"batch_results_{timestamp}.json"
            self.export_json(json_file)
        
        # 3. CSV Export
        if self.results:
            csv_file = self.output_dir / f"batch_results_{timestamp}.csv"
            self.export_csv(csv_file)
        
        # 4. Error Report
        if self.errors:
            error_file = self.output_dir / f"errors_{timestamp}.json"
            self.export_errors(error_file)
        
        # 5. Detailed Report
        report_file = self.output_dir / f"detailed_report_{timestamp}.txt"
        self.generate_detailed_report(report_file)
        
        print(f"\n✅ All reports saved to: {self.output_dir}")
    
    def print_statistics(self):
        """Print summary statistics"""
        if not self.results:
            return
        
        total = len(self.results)
        high_conf = sum(1 for r in self.results if r.confidence_score >= 80)
        medium_conf = sum(1 for r in self.results if 50 <= r.confidence_score < 80)
        low_conf = sum(1 for r in self.results if r.confidence_score < 50)
        
        avg_confidence = sum(r.confidence_score for r in self.results) / total
        
        # Bank distribution
        bank_counts = {}
        for result in self.results:
            bank_counts[result.issuer] = bank_counts.get(result.issuer, 0) + 1
        
        print("\n📈 STATISTICS")
        print("-" * 40)
        print(f"Total Processed:     {total}")
        print(f"Successful:          {total - len(self.errors)}")
        print(f"Failed:              {len(self.errors)}")
        print()
        print(f"High Confidence:     {high_conf} (≥80%)")
        print(f"Medium Confidence:   {medium_conf} (50-79%)")
        print(f"Low Confidence:      {low_conf} (<50%)")
        print()
        print(f"Average Confidence:  {avg_confidence:.1f}%")
        print()
        print("Bank Distribution:")
        for bank, count in sorted(bank_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {bank:20s} {count:3d} ({count/total*100:.1f}%)")
    
    def export_json(self, filepath: Path):
        """Export results to JSON"""
        data = [asdict(r) for r in self.results]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\n💾 JSON saved: {filepath.name}")
    
    def export_csv(self, filepath: Path):
        """Export results to CSV"""
        df = pd.DataFrame([asdict(r) for r in self.results])
        df.to_csv(filepath, index=False)
        print(f"💾 CSV saved:  {filepath.name}")
    
    def export_errors(self, filepath: Path):
        """Export error log"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.errors, f, indent=2, ensure_ascii=False)
        print(f"⚠️  Errors saved: {filepath.name}")
    
    def generate_detailed_report(self, filepath: Path):
        """Generate detailed text report"""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("CREDIT CARD STATEMENT PARSER - DETAILED REPORT\n")
            f.write("=" * 70 + "\n\n")
            
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Files: {len(self.results)}\n")
            f.write(f"Errors: {len(self.errors)}\n\n")
            
            # Detailed results
            f.write("EXTRACTED DATA\n")
            f.write("-" * 70 + "\n\n")
            
            for idx, result in enumerate(self.results, 1):
                f.write(f"[{idx}] {result.issuer}\n")
                f.write(f"    Cardholder:     {result.card_holder or 'N/A'}\n")
                f.write(f"    Card Last 4:    {result.card_last_4 or 'N/A'}\n")
                f.write(f"    Billing Cycle:  {result.billing_cycle or 'N/A'}\n")
                f.write(f"    Due Date:       {result.payment_due_date or 'N/A'}\n")
                f.write(f"    Total Due:      {result.total_due or 'N/A'}\n")
                f.write(f"    Confidence:     {result.confidence_score:.1f}%\n")
                f.write("\n")
            
            # Errors
            if self.errors:
                f.write("\nERRORS\n")
                f.write("-" * 70 + "\n\n")
                for error in self.errors:
                    f.write(f"File: {error['file']}\n")
                    f.write(f"Error: {error['error']}\n\n")
        
        print(f"📄 Report saved: {filepath.name}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Batch process credit card statement PDFs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all PDFs in current directory
  python batch_process.py .
  
  # Process PDFs in specific directory
  python batch_process.py data/statements
  
  # Process recursively (including subdirectories)
  python batch_process.py data/ --recursive
  
  # Custom output directory
  python batch_process.py data/ --output reports/
        """
    )
    
    parser.add_argument(
        'directory',
        help='Directory containing PDF files'
    )
    
    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Process subdirectories recursively'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='output',
        help='Output directory for reports (default: output/)'
    )
    
    args = parser.parse_args()
    
    # Print header
    print("=" * 60)
    print("   CREDIT CARD STATEMENT BATCH PROCESSOR")
    print("=" * 60)
    print()
    
    # Create processor and run
    processor = BatchProcessor(output_dir=args.output)
    processor.process_directory(args.directory, recursive=args.recursive)
    
    print("\n" + "=" * 60)
    print("✅ PROCESSING COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Processing interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error: {str(e)}")
        sys.exit(1)