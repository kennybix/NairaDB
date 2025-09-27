#!/usr/bin/env python3
"""
Data validation utility for NairaDB project.
Validates the integrity and quality of fetched data.
"""

import sys
import pandas as pd
from pathlib import Path
from datetime import datetime
import json

sys.path.insert(0, str(Path(__file__).parent))


class DataValidator:
    """Validates NGX market data for consistency and quality."""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.output_dir = self.data_dir / "output"
        self.validation_results = []

    def validate_file_exists(self, filename: str) -> bool:
        """Check if a required file exists."""
        filepath = self.output_dir / filename
        exists = filepath.exists()
        self.validation_results.append({
            "check": f"File exists: {filename}",
            "status": "PASS" if exists else "FAIL",
            "details": f"File {'found' if exists else 'not found'} at {filepath}"
        })
        return exists

    def validate_csv_structure(self, filename: str) -> bool:
        """Validate CSV file structure and content."""
        filepath = self.output_dir / filename
        if not filepath.exists():
            return False

        try:
            df = pd.read_csv(filepath)

            is_valid = True

            if df.empty:
                self.validation_results.append({
                    "check": f"CSV not empty: {filename}",
                    "status": "FAIL",
                    "details": "CSV file is empty"
                })
                is_valid = False
            else:
                self.validation_results.append({
                    "check": f"CSV not empty: {filename}",
                    "status": "PASS",
                    "details": f"Contains {len(df)} rows and {len(df.columns)} columns"
                })

            if df.columns.empty:
                self.validation_results.append({
                    "check": f"CSV has columns: {filename}",
                    "status": "FAIL",
                    "details": "No columns found"
                })
                is_valid = False
            else:
                self.validation_results.append({
                    "check": f"CSV has columns: {filename}",
                    "status": "PASS",
                    "details": f"Columns: {', '.join(df.columns[:5])}{' ...' if len(df.columns) > 5 else ''}"
                })

            return is_valid

        except Exception as e:
            self.validation_results.append({
                "check": f"CSV readable: {filename}",
                "status": "FAIL",
                "details": f"Error reading CSV: {str(e)}"
            })
            return False

    def validate_date_format(self, filename: str) -> bool:
        """Validate that date columns are in YYYY-MM-DD format."""
        filepath = self.output_dir / filename
        if not filepath.exists():
            return False

        try:
            df = pd.read_csv(filepath)
            date_columns = [col for col in df.columns if 'date' in col.lower()]

            if not date_columns:
                self.validation_results.append({
                    "check": f"Date format validation: {filename}",
                    "status": "SKIP",
                    "details": "No date columns found"
                })
                return True

            all_valid = True
            for col in date_columns:
                sample_dates = df[col].dropna().head(10)
                valid_format = all(
                    pd.to_datetime(date, format='%Y-%m-%d', errors='coerce') is not pd.NaT
                    for date in sample_dates
                )

                if valid_format:
                    self.validation_results.append({
                        "check": f"Date format in {col}",
                        "status": "PASS",
                        "details": "Dates are in YYYY-MM-DD format"
                    })
                else:
                    self.validation_results.append({
                        "check": f"Date format in {col}",
                        "status": "FAIL",
                        "details": "Some dates not in YYYY-MM-DD format"
                    })
                    all_valid = False

            return all_valid

        except Exception as e:
            self.validation_results.append({
                "check": f"Date validation: {filename}",
                "status": "FAIL",
                "details": f"Error validating dates: {str(e)}"
            })
            return False

    def validate_companies_list(self) -> bool:
        """Validate the companies list JSON file."""
        filepath = self.output_dir / "companies_list.json"
        if not filepath.exists():
            self.validation_results.append({
                "check": "Companies list exists",
                "status": "FAIL",
                "details": "companies_list.json not found"
            })
            return False

        try:
            with open(filepath, 'r') as f:
                companies = json.load(f)

            if not companies:
                self.validation_results.append({
                    "check": "Companies list not empty",
                    "status": "FAIL",
                    "details": "No companies found in list"
                })
                return False

            self.validation_results.append({
                "check": "Companies list validation",
                "status": "PASS",
                "details": f"Found {len(companies)} unique companies"
            })
            return True

        except Exception as e:
            self.validation_results.append({
                "check": "Companies list readable",
                "status": "FAIL",
                "details": f"Error reading companies list: {str(e)}"
            })
            return False

    def check_data_integrity(self, filename: str) -> bool:
        """Check for data integrity issues like duplicates and null values."""
        filepath = self.output_dir / filename
        if not filepath.exists():
            return False

        try:
            df = pd.read_csv(filepath)

            duplicates = df.duplicated().sum()
            if duplicates > 0:
                self.validation_results.append({
                    "check": f"No duplicates in {filename}",
                    "status": "WARNING",
                    "details": f"Found {duplicates} duplicate rows"
                })
            else:
                self.validation_results.append({
                    "check": f"No duplicates in {filename}",
                    "status": "PASS",
                    "details": "No duplicate rows found"
                })

            null_percentage = (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100
            if null_percentage > 50:
                self.validation_results.append({
                    "check": f"Null values check in {filename}",
                    "status": "WARNING",
                    "details": f"{null_percentage:.1f}% of data is null"
                })
            else:
                self.validation_results.append({
                    "check": f"Null values check in {filename}",
                    "status": "PASS",
                    "details": f"{null_percentage:.1f}% of data is null (acceptable)"
                })

            return True

        except Exception as e:
            self.validation_results.append({
                "check": f"Data integrity: {filename}",
                "status": "FAIL",
                "details": f"Error checking integrity: {str(e)}"
            })
            return False

    def print_report(self):
        """Print validation report."""
        print("\n" + "=" * 60)
        print("DATA VALIDATION REPORT")
        print("=" * 60)
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        pass_count = sum(1 for r in self.validation_results if r['status'] == 'PASS')
        fail_count = sum(1 for r in self.validation_results if r['status'] == 'FAIL')
        warning_count = sum(1 for r in self.validation_results if r['status'] == 'WARNING')

        for result in self.validation_results:
            status_symbol = {
                'PASS': '[PASS]',
                'FAIL': '[FAIL]',
                'WARNING': '[WARN]',
                'SKIP': '[SKIP]'
            }.get(result['status'], '[?]')

            print(f"{status_symbol} {result['check']}")
            print(f"  Status: {result['status']}")
            print(f"  Details: {result['details']}")
            print()

        print("=" * 60)
        print(f"Summary: {pass_count} PASS, {fail_count} FAIL, {warning_count} WARNING")
        print("=" * 60)

        return fail_count == 0

    def run_all_validations(self):
        """Run all validation checks."""
        self.validate_file_exists("ngx_consolidated.csv")
        self.validate_csv_structure("ngx_consolidated.csv")
        self.validate_date_format("ngx_consolidated.csv")
        self.validate_companies_list()
        self.check_data_integrity("ngx_consolidated.csv")

        return self.print_report()


def main():
    validator = DataValidator()
    success = validator.run_all_validations()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()