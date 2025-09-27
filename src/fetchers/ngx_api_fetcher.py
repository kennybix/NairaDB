#!/usr/bin/env python3
"""
NGX API Fetcher - Direct API access to NGX equities data.
This fetcher bypasses the need for Selenium by directly calling the NGX REST API.
"""

import os
import logging
import pandas as pd
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential
import json
import math

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ngx_api_fetcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NGXAPIFetcher:
    """Fetches NGX equities data directly from their REST API."""

    def __init__(self, data_dir: str = "data"):
        self.api_base = "https://doclib.ngxgroup.com/REST"
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"
        self.output_dir = self.data_dir / "output"

        for dir_path in [self.raw_dir, self.processed_dir, self.output_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Origin': 'https://ngxgroup.com',
            'Referer': 'https://ngxgroup.com/'
        })

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def fetch_page(self, page: int = 1, pageSize: int = 100) -> Optional[Dict]:
        """Fetch a single page of equities data from the API."""
        endpoint = f"{self.api_base}/api/statistics/equities/"
        params = {
            'market': '',
            'sector': '',
            'orderby': 'ASC',
            'pageSize': pageSize,
            'pageNo': page
        }

        try:
            logger.info(f"Fetching page {page} with size {pageSize}")
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()
            logger.info(f"Page {page}: Got {len(data.get('data', []))} records")
            return data

        except requests.RequestException as e:
            logger.error(f"Error fetching page {page}: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON for page {page}: {e}")
            return None

    def fetch_all_equities(self) -> Optional[pd.DataFrame]:
        """Fetch all equities data from the API with pagination."""
        all_data = []
        page = 1
        pageSize = 100
        total_pages = None

        while True:
            page_data = self.fetch_page(page, pageSize)

            if not page_data:
                logger.warning(f"Failed to fetch page {page}")
                break

            # Extract records from this page
            records = page_data.get('data', [])
            if records:
                all_data.extend(records)

            # Get pagination info
            if total_pages is None and 'totalRecords' in page_data:
                total_records = page_data.get('totalRecords', 0)
                total_pages = math.ceil(total_records / pageSize)
                logger.info(f"Total records: {total_records}, Total pages: {total_pages}")

            # Check if we've reached the last page
            if not records or (total_pages and page >= total_pages):
                break

            page += 1

            # Safety limit
            if page > 100:
                logger.warning("Reached maximum page limit (100)")
                break

        if not all_data:
            logger.error("No data fetched from API")
            return None

        # Convert to DataFrame
        df = pd.DataFrame(all_data)
        logger.info(f"Total records fetched: {len(df)}")

        # Save raw JSON data
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_file = self.raw_dir / f"ngx_api_raw_{timestamp}.json"
        with open(json_file, 'w') as f:
            json.dump(all_data, f, indent=2)
        logger.info(f"Raw JSON saved to {json_file}")

        return df

    def process_api_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process and standardize the API data."""
        # Common field mappings from API to standard format
        field_mapping = {
            'CompanyName': 'Company',
            'Symbol': 'Symbol',
            'SymbolCode': 'Symbol_Code',
            'SectorName': 'Sector',
            'OpenPrice': 'Open',
            'HighPrice': 'High',
            'LowPrice': 'Low',
            'ClosePrice': 'Close',
            'PrevClose': 'Previous_Close',
            'Change': 'Change',
            'ChangePercent': 'Change_Percent',
            'Volume': 'Volume',
            'Value': 'Value',
            'Deals': 'Deals',
            'MarketCap': 'Market_Cap',
            'Week52High': '52_Week_High',
            'Week52Low': '52_Week_Low',
            'YTDPercent': 'YTD_Change_Percent',
            'TradeDate': 'Trade_Date',
            'LastTradeDate': 'Last_Trade_Date'
        }

        # Rename columns based on available fields
        rename_dict = {}
        for old_name, new_name in field_mapping.items():
            if old_name in df.columns:
                rename_dict[old_name] = new_name

        if rename_dict:
            df = df.rename(columns=rename_dict)
            logger.info(f"Renamed {len(rename_dict)} columns")

        # Standardize date columns
        date_columns = [col for col in df.columns if 'date' in col.lower()]
        for col in date_columns:
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%Y-%m-%d')
                logger.info(f"Standardized dates in column: {col}")
            except Exception as e:
                logger.warning(f"Could not standardize dates in {col}: {e}")

        # Add fetch timestamp
        df['Fetch_Date'] = datetime.now().strftime('%Y-%m-%d')

        return df

    def save_data(self, df: pd.DataFrame):
        """Save the processed data to various formats."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save as CSV
        csv_file = self.output_dir / f"ngx_api_data_{timestamp}.csv"
        df.to_csv(csv_file, index=False)
        logger.info(f"Data saved to {csv_file}")

        # Save consolidated version
        consolidated_file = self.output_dir / "ngx_consolidated.csv"
        df.to_csv(consolidated_file, index=False)
        logger.info(f"Consolidated data saved to {consolidated_file}")

        # Extract and save companies list
        if 'Symbol' in df.columns:
            companies = df['Symbol'].dropna().unique().tolist()
            companies_file = self.output_dir / "companies_list.json"
            with open(companies_file, 'w') as f:
                json.dump(companies, f, indent=2)
            logger.info(f"Companies list ({len(companies)} companies) saved to {companies_file}")

        return consolidated_file

    def run(self) -> bool:
        """Main execution method to fetch and process NGX API data."""
        logger.info("Starting NGX API data fetch")

        try:
            # Fetch all data from API
            df = self.fetch_all_equities()
            if df is None or df.empty:
                logger.error("No data fetched from API")
                return False

            # Process the data
            df = self.process_api_data(df)

            # Save the data
            output_file = self.save_data(df)

            # Print summary
            logger.info("=" * 60)
            logger.info("Data Fetch Summary:")
            logger.info(f"Total Records: {len(df)}")
            if 'Symbol' in df.columns:
                logger.info(f"Unique Companies: {df['Symbol'].nunique()}")
            if 'Sector' in df.columns:
                logger.info(f"Sectors: {df['Sector'].nunique()}")
            logger.info(f"Output File: {output_file}")
            logger.info("=" * 60)

            return True

        except Exception as e:
            logger.error(f"Unexpected error during data fetch: {e}")
            return False


if __name__ == "__main__":
    fetcher = NGXAPIFetcher()
    success = fetcher.run()
    if success:
        print("\n[SUCCESS] API data fetching completed successfully!")
    else:
        print("\n[FAILED] API data fetching failed. Check logs for details.")