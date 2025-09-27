#!/usr/bin/env python3
"""
Main script to fetch NGX equities price list data.
Phase 1 of the NairaDB project.
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.fetchers.ngx_fetcher import NGXDataFetcher


def main():
    print("=" * 60)
    print("NGX Equities Data Fetcher - Phase 1")
    print("=" * 60)

    fetcher = NGXDataFetcher()

    print("\nStarting data fetch process...")
    success = fetcher.run()

    if success:
        print("\n[SUCCESS] Data fetching completed successfully!")
        print(f"Check the following directories for output:")
        print(f"  - Consolidated data: data/output/ngx_consolidated.csv")
        print(f"  - Companies list: data/output/companies_list.json")
        print(f"  - Raw data backups: data/raw/")
    else:
        print("\n[FAILED] Data fetching failed. Please check logs/ngx_fetcher.log for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()