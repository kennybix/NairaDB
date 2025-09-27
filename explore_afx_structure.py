#!/usr/bin/env python3
"""
Explore AFX website structure to understand available historical data.
"""

import requests
from bs4 import BeautifulSoup
import json
from pathlib import Path

def explore_afx_page(symbol: str):
    """Explore a single AFX company page to understand data structure."""

    # Clean symbol - remove brackets and content
    clean_symbol = symbol.split('[')[0].strip().lower()
    url = f"https://afx.kwayisi.org/ngx/{clean_symbol}.html"

    print(f"\nExploring {symbol} at {url}")
    print("-" * 60)

    try:
        response = requests.get(url, timeout=10)

        if response.status_code == 404:
            print(f"  [404] Page not found for {symbol}")
            return None

        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        # Find all tables
        tables = soup.find_all('table')
        print(f"  Tables found: {len(tables)}")

        data_info = {}

        for idx, table in enumerate(tables):
            # Check table headers
            headers = []
            thead = table.find('thead')
            if thead:
                header_row = thead.find('tr')
                if header_row:
                    headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]

            # Count rows
            tbody = table.find('tbody') or table
            rows = tbody.find_all('tr')

            print(f"    Table {idx + 1}: {len(rows)} rows")
            if headers:
                print(f"      Headers: {headers}")

            # Check if this is the trading history table
            if any('Date' in h for h in headers) and any('Volume' in h for h in headers):
                data_info['trading_history'] = {
                    'headers': headers,
                    'row_count': len(rows)
                }

                # Get sample data from first and last row
                if rows:
                    first_row = [td.get_text(strip=True) for td in rows[0].find_all(['td', 'th'])]
                    last_row = [td.get_text(strip=True) for td in rows[-1].find_all(['td', 'th'])]
                    data_info['trading_history']['first_row'] = first_row
                    data_info['trading_history']['last_row'] = last_row
                    print(f"      Date range: {first_row[0] if first_row else 'N/A'} to {last_row[0] if last_row else 'N/A'}")

        # Check for any scripts that might contain data
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string and ('data' in script.string.lower() or 'chart' in script.string.lower()):
                print(f"  Found potential data script")

        # Look for performance data
        perf_sections = soup.find_all(['div', 'span', 'td'], string=lambda text: text and any(period in text for period in ['1WK', '4WK', '3MO', '6MO', '1YR', 'YTD']))
        if perf_sections:
            print(f"  Performance data sections found: {len(perf_sections)}")

        return data_info

    except requests.RequestException as e:
        print(f"  Error fetching page: {e}")
        return None


def main():
    """Main exploration function."""

    # Load companies list
    companies_file = Path("data/output/companies_list.json")
    with open(companies_file, 'r') as f:
        companies = json.load(f)

    print(f"Total companies to explore: {len(companies)}")

    # Test a sample of companies
    sample_companies = companies[:5]  # Test first 5

    results = {}
    for company in sample_companies:
        data_info = explore_afx_page(company)
        if data_info:
            results[company] = data_info

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    for company, info in results.items():
        print(f"\n{company}:")
        if 'trading_history' in info:
            th = info['trading_history']
            print(f"  - Trading history: {th['row_count']} days")
            if 'first_row' in th and 'last_row' in th:
                print(f"  - Date range: {th['first_row'][0]} to {th['last_row'][0]}")

    print("\n" + "=" * 60)
    print("PHASE 2 PLAN")
    print("=" * 60)
    print("1. Scrape trading history tables from each company's AFX page")
    print("2. Tables contain: Date, Volume, Close, Change, Change%")
    print("3. Combine all historical data into a single Parquet file")
    print("4. No chart digitization needed - data is already in table format!")


if __name__ == "__main__":
    main()