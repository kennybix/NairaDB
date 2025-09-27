#!/usr/bin/env python3
"""
Check if NGX website requires dynamic loading (JavaScript) to display data.
This will help determine if we need Selenium or if BeautifulSoup is sufficient.
"""

import requests
from bs4 import BeautifulSoup
import json
from pathlib import Path

def check_ngx_structure():
    """Analyze the NGX equities page structure."""

    url = "https://ngxgroup.com/exchange/data/equities-price-list/"

    # Headers to mimic a browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }

    print("Fetching NGX equities page...")
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")

    soup = BeautifulSoup(response.content, 'lxml')

    # Check for tables
    tables = soup.find_all('table')
    print(f"\nTables found: {len(tables)}")

    # Check for iframes (might contain the data)
    iframes = soup.find_all('iframe')
    print(f"Iframes found: {len(iframes)}")
    for iframe in iframes:
        print(f"  - Iframe src: {iframe.get('src', 'No src')}")

    # Check for data containers
    divs_with_data = soup.find_all('div', class_=['data', 'table', 'price-list', 'equities'])
    print(f"Potential data divs: {len(divs_with_data)}")

    # Check for JavaScript that might load data
    scripts = soup.find_all('script')
    js_data_loaders = []
    for script in scripts:
        if script.string:
            if any(keyword in script.string.lower() for keyword in ['datatable', 'ajax', 'fetch', 'load', 'getdata']):
                js_data_loaders.append(script.string[:200])

    print(f"\nJavaScript data loaders found: {len(js_data_loaders)}")

    # Check for API endpoints in scripts
    api_endpoints = []
    for script in scripts:
        if script.string:
            if 'api' in script.string.lower() or 'endpoint' in script.string.lower():
                # Extract potential API URLs
                lines = script.string.split('\n')
                for line in lines:
                    if 'api' in line.lower() or 'url' in line.lower():
                        api_endpoints.append(line.strip()[:100])

    if api_endpoints:
        print(f"\nPotential API endpoints found:")
        for endpoint in api_endpoints[:5]:
            print(f"  - {endpoint}")

    # Check for download links
    download_links = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        if any(ext in href.lower() for ext in ['.xlsx', '.xls', '.csv', 'download', 'export']):
            download_links.append(href)

    if download_links:
        print(f"\nDownload links found:")
        for link in download_links[:5]:
            print(f"  - {link}")

    # Check for embedded data
    embedded_data = soup.find_all(['script'], type='application/json')
    print(f"\nEmbedded JSON data blocks: {len(embedded_data)}")

    # Save the HTML for manual inspection
    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)
    html_file = output_dir / "ngx_page_structure.html"
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(response.text)
    print(f"\nFull HTML saved to: {html_file}")

    # Check if there's a specific data container
    main_content = soup.find('main') or soup.find('div', id='content') or soup.find('div', class_='content')
    if main_content:
        # Look for data patterns
        text_content = main_content.get_text()
        if 'symbol' in text_content.lower() or 'price' in text_content.lower():
            print("\nFound potential price data in main content area")

    return response.text

if __name__ == "__main__":
    print("=" * 60)
    print("NGX Website Structure Analysis")
    print("=" * 60)

    html_content = check_ngx_structure()

    print("\n" + "=" * 60)
    print("Analysis Complete")
    print("=" * 60)
    print("\nRecommendation:")
    print("Based on the analysis, we can determine the best scraping approach.")