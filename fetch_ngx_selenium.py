#!/usr/bin/env python3
"""
Main script to fetch NGX data using Selenium.
Handles JavaScript-rendered content.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.fetchers.ngx_selenium_fetcher import NGXSeleniumFetcher


def main():
    print("=" * 60)
    print("NGX Equities Data Fetcher (Selenium)")
    print("=" * 60)
    print("\nIMPORTANT: This requires Chrome or Edge browser installed")
    print("To install required packages: pip install -r requirements_selenium.txt")
    print("=" * 60)

    # Ask user about headless mode
    headless_input = input("\nRun in headless mode? (y/n, default=y): ").strip().lower()
    headless = headless_input != 'n'

    print(f"\nStarting fetch with headless={headless}...")

    fetcher = NGXSeleniumFetcher(headless=headless)
    success = fetcher.run()

    if success:
        print("\n[SUCCESS] Data fetching completed successfully!")
        print(f"Check the following directories for output:")
        print(f"  - Consolidated data: data/output/ngx_consolidated.csv")
        print(f"  - Companies list: data/output/companies_list.json")
        print(f"  - Raw data backups: data/raw/")
    else:
        print("\n[FAILED] Data fetching failed. Please check logs/ngx_selenium_fetcher.log for details.")
        print("\nTroubleshooting:")
        print("1. Ensure Chrome or Edge browser is installed")
        print("2. Install selenium: pip install selenium webdriver-manager")
        print("3. Check internet connection")
        print("4. Try running with headless=False to see what's happening")
        sys.exit(1)


if __name__ == "__main__":
    main()