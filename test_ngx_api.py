#!/usr/bin/env python3
"""
Test different NGX API endpoints and parameters to find the working configuration.
"""

import requests
import json

def test_api_endpoints():
    """Test various API endpoint configurations."""

    base_url = "https://doclib.ngxgroup.com/REST"

    # Different endpoint variations to test
    endpoints = [
        "/api/statistics/equities/",
        "/api/statistics/equities",
        "/api/statistics/mktstatus",
        "/api/statistics/dailypricelist",
        "/api/statistics/dailypricesheet"
    ]

    # Different parameter combinations
    param_sets = [
        {},  # No parameters
        {'market': '', 'sector': ''},  # Empty parameters
        {'pageNo': '1', 'pageSize': '10'},  # Pagination
        {'orderby': 'ASC'},  # Ordering
        {'market': 'ALL'},  # Market parameter
    ]

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Referer': 'https://ngxgroup.com/'
    }

    print("Testing NGX API Endpoints...")
    print("=" * 60)

    working_endpoints = []

    for endpoint in endpoints:
        for params in param_sets:
            url = base_url + endpoint
            try:
                print(f"\nTesting: {endpoint}")
                print(f"Params: {params}")

                response = requests.get(url, params=params, headers=headers, timeout=10)
                print(f"Status: {response.status_code}")

                if response.status_code == 200:
                    try:
                        data = response.json()
                        if isinstance(data, dict):
                            print(f"Response type: dict with keys: {list(data.keys())[:5]}")
                            if 'data' in data:
                                print(f"Data records: {len(data['data'])} items")
                        elif isinstance(data, list):
                            print(f"Response type: list with {len(data)} items")

                        working_endpoints.append({
                            'endpoint': endpoint,
                            'params': params,
                            'status': 200,
                            'sample': str(data)[:200] if data else None
                        })

                        # Save successful response
                        with open(f"data/raw/api_test_{endpoint.replace('/', '_')}.json", 'w') as f:
                            json.dump(data, f, indent=2)

                    except json.JSONDecodeError:
                        print("Response is not JSON")

                elif response.status_code == 404:
                    print("Endpoint not found")
                else:
                    print(f"Error: {response.status_code}")

            except requests.RequestException as e:
                print(f"Request failed: {str(e)[:100]}")

    print("\n" + "=" * 60)
    print("Working endpoints found:")
    for we in working_endpoints:
        print(f"\n{we['endpoint']} with params {we['params']}")
        if we['sample']:
            print(f"Sample: {we['sample'][:100]}...")

    return working_endpoints


def test_direct_table_fetch():
    """Test if we can get the table data directly from the page."""

    print("\n" + "=" * 60)
    print("Testing direct page fetch with table parsing...")

    url = "https://ngxgroup.com/exchange/data/equities-price-list/"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        print(f"Page status: {response.status_code}")

        # Check if there's a data table in the HTML
        if 'table' in response.text.lower():
            print("Found table elements in HTML")

            # Check for data patterns
            if 'symbol' in response.text.lower():
                print("Found 'symbol' in page content")
            if 'price' in response.text.lower():
                print("Found 'price' in page content")
            if 'volume' in response.text.lower():
                print("Found 'volume' in page content")

        # Look for JavaScript data
        if 'var data' in response.text or 'const data' in response.text:
            print("Found JavaScript data variables")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    working = test_api_endpoints()
    test_direct_table_fetch()

    if working:
        print("\n✓ Found working API endpoints!")
    else:
        print("\n✗ No working API endpoints found. May need to use Selenium for dynamic content.")