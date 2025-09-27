#!/usr/bin/env python3
"""
Phase 2: Digitize Historical Data
Main script to extract historical price data from AFX Highcharts for all NGX companies.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.historical.afx_highcharts_scraper import AFXHighchartsScraper


def main():
    print("=" * 60)
    print("NGX Historical Data Digitization - Phase 2")
    print("=" * 60)
    print("\nThis will extract historical price data from AFX website")
    print("using Highcharts data for all companies identified in Phase 1.")
    print("-" * 60)

    # Ask user about mode
    mode_input = input("\nRun in test mode (first 5 companies only)? (y/n, default=n): ").strip().lower()
    test_mode = mode_input == 'y'

    headless_input = input("Run browser in headless mode? (y/n, default=y): ").strip().lower()
    headless = headless_input != 'n'

    print(f"\nStarting extraction with:")
    print(f"  - Mode: {'TEST (5 companies)' if test_mode else 'FULL (all companies)'}")
    print(f"  - Browser: {'Headless' if headless else 'Visible'}")
    print("-" * 60)

    scraper = AFXHighchartsScraper(headless=headless)

    if test_mode:
        # Test with first 5 companies
        companies_file = Path("data/output/companies_list.json")
        import json

        with open(companies_file, 'r') as f:
            companies = json.load(f)[:5]

        print(f"\nTest mode - Processing: {', '.join(companies)}")

        test_file = Path("data/historical/test_companies.json")
        with open(test_file, 'w') as f:
            json.dump(companies, f)

        success = scraper.run(test_file)
    else:
        print("\nProcessing all companies. This may take a while...")
        print("Progress will be shown below:")
        success = scraper.run()

    if success:
        print("\n[SUCCESS] Historical data extraction completed!")
        print("\nOutput files:")
        print("  - Parquet: data/output/ngx_historical_data.parquet")
        print("  - CSV: data/output/ngx_historical_data.csv")
        print("  - Individual JSON: data/historical/[symbol]_history.json")

        # Show how to read the parquet file
        print("\nTo read the data in Python:")
        print("  import pandas as pd")
        print("  df = pd.read_parquet('data/output/ngx_historical_data.parquet')")
        print("  print(df.head())")
    else:
        print("\n[FAILED] Historical data extraction failed.")
        print("Check logs/afx_historical_scraper.log for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()