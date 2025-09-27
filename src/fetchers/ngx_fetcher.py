import os
import logging
import pandas as pd
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential
from bs4 import BeautifulSoup
import json
from io import StringIO

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ngx_fetcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NGXDataFetcher:
    """Fetches and consolidates NGX equities price list data."""

    def __init__(self, data_dir: str = "data"):
        self.base_url = "https://ngxgroup.com/exchange/data/equities-price-list/"
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"
        self.output_dir = self.data_dir / "output"

        for dir_path in [self.raw_dir, self.processed_dir, self.output_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def fetch_excel_direct(self) -> Optional[pd.DataFrame]:
        """Try to fetch Excel file directly from NGX."""
        excel_urls = [
            "https://ngxgroup.com/wp-content/uploads/NGX-Equities-Price-List.xlsx",
            "https://ngxgroup.com/wp-content/uploads/NGX-Equities-Price-List.xls",
            "https://ngxgroup.com/exchange/data/equities-price-list/download"
        ]

        for url in excel_urls:
            try:
                logger.info(f"Trying to fetch Excel from {url}")
                response = self.session.get(url, timeout=30)
                if response.status_code == 200:
                    # Save the Excel file temporarily
                    temp_file = self.raw_dir / f"temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                    with open(temp_file, 'wb') as f:
                        f.write(response.content)

                    # Try to read the Excel file
                    df = pd.read_excel(temp_file, sheet_name=0)
                    logger.info(f"Successfully fetched Excel data with {len(df)} rows")
                    return df
            except Exception as e:
                logger.warning(f"Failed to fetch from {url}: {e}")
                continue

        return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def fetch_price_list(self) -> Optional[pd.DataFrame]:
        """Fetch the current NGX equities price list."""
        try:
            # First try to get Excel file directly
            df = self.fetch_excel_direct()
            if df is not None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                raw_file = self.raw_dir / f"ngx_raw_{timestamp}.csv"
                df.to_csv(raw_file, index=False)
                logger.info(f"Raw data saved to {raw_file}")
                return df

            # Fallback to HTML parsing
            logger.info(f"Fetching HTML from {self.base_url}")
            response = self.session.get(self.base_url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Look for download links
            download_links = soup.find_all('a', href=True)
            for link in download_links:
                href = link['href']
                if any(ext in href.lower() for ext in ['.xlsx', '.xls', '.csv']):
                    logger.info(f"Found download link: {href}")
                    # Try to download the file
                    if not href.startswith('http'):
                        href = f"https://ngxgroup.com{href}"
                    try:
                        file_response = self.session.get(href, timeout=30)
                        if file_response.status_code == 200:
                            # Determine file type and read accordingly
                            if '.csv' in href.lower():
                                df = pd.read_csv(StringIO(file_response.text))
                            else:
                                temp_file = self.raw_dir / f"temp_download.xlsx"
                                with open(temp_file, 'wb') as f:
                                    f.write(file_response.content)
                                df = pd.read_excel(temp_file)

                            if not df.empty:
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                raw_file = self.raw_dir / f"ngx_raw_{timestamp}.csv"
                                df.to_csv(raw_file, index=False)
                                logger.info(f"Raw data saved to {raw_file}")
                                return df
                    except Exception as e:
                        logger.warning(f"Failed to download from {href}: {e}")

            # Try to parse tables from HTML
            tables = soup.find_all('table')
            if not tables:
                logger.warning("No tables found in the response")
                return None

            dfs = []
            for table in tables:
                try:
                    # Convert table to string and wrap in StringIO
                    table_html = str(table)
                    df = pd.read_html(StringIO(table_html))[0]
                    if not df.empty:
                        dfs.append(df)
                except Exception as e:
                    logger.warning(f"Error parsing table: {e}")
                    continue

            if not dfs:
                logger.warning("No valid data frames extracted")
                return None

            combined_df = pd.concat(dfs, ignore_index=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            raw_file = self.raw_dir / f"ngx_raw_{timestamp}.csv"
            combined_df.to_csv(raw_file, index=False)
            logger.info(f"Raw data saved to {raw_file}")

            return combined_df

        except requests.RequestException as e:
            logger.error(f"Error fetching data: {e}")
            return None

    def standardize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize all date columns to YYYY-MM-DD format."""
        date_columns = []
        for col in df.columns:
            if 'date' in col.lower() or 'time' in col.lower():
                date_columns.append(col)

        for col in date_columns:
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%Y-%m-%d')
                logger.info(f"Standardized dates in column: {col}")
            except Exception as e:
                logger.warning(f"Could not standardize dates in {col}: {e}")

        return df

    def load_existing_data(self) -> Optional[pd.DataFrame]:
        """Load existing consolidated data if available."""
        consolidated_file = self.output_dir / "ngx_consolidated.csv"
        if consolidated_file.exists():
            logger.info(f"Loading existing data from {consolidated_file}")
            return pd.read_csv(consolidated_file)
        return None

    def merge_data(self, new_df: pd.DataFrame, existing_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Merge new data with existing data, removing duplicates."""
        if existing_df is None:
            return new_df

        logger.info("Merging new data with existing data")

        combined_df = pd.concat([existing_df, new_df], ignore_index=True)

        combined_df = combined_df.drop_duplicates()

        date_cols = [col for col in combined_df.columns if 'date' in col.lower()]
        if date_cols:
            combined_df = combined_df.sort_values(by=date_cols[0], ascending=False)

        logger.info(f"Merged data: {len(combined_df)} total records")
        return combined_df

    def save_consolidated_data(self, df: pd.DataFrame):
        """Save the consolidated data to CSV."""
        output_file = self.output_dir / "ngx_consolidated.csv"
        df.to_csv(output_file, index=False)
        logger.info(f"Consolidated data saved to {output_file}")

        backup_file = self.output_dir / f"ngx_backup_{datetime.now().strftime('%Y%m%d')}.csv"
        df.to_csv(backup_file, index=False)
        logger.info(f"Backup saved to {backup_file}")

    def get_unique_companies(self, df: pd.DataFrame) -> list:
        """Extract unique company symbols/names from the data."""
        symbol_columns = ['Symbol', 'SYMBOL', 'Ticker', 'TICKER', 'Code', 'CODE']

        for col in symbol_columns:
            if col in df.columns:
                companies = df[col].dropna().unique().tolist()
                logger.info(f"Found {len(companies)} unique companies")
                return companies

        name_columns = ['Company', 'COMPANY', 'Name', 'NAME', 'Security', 'SECURITY']
        for col in name_columns:
            if col in df.columns:
                companies = df[col].dropna().unique().tolist()
                logger.info(f"Found {len(companies)} unique companies")
                return companies

        return []

    def run(self):
        """Main execution method to fetch and consolidate NGX data."""
        logger.info("Starting NGX data fetch and consolidation")

        existing_data = self.load_existing_data()

        new_data = self.fetch_price_list()
        if new_data is None:
            logger.error("Failed to fetch new data")
            return False

        new_data = self.standardize_dates(new_data)

        consolidated_data = self.merge_data(new_data, existing_data)

        self.save_consolidated_data(consolidated_data)

        companies = self.get_unique_companies(consolidated_data)
        if companies:
            companies_file = self.output_dir / "companies_list.json"
            with open(companies_file, 'w') as f:
                json.dump(companies, f, indent=2)
            logger.info(f"Companies list saved to {companies_file}")

        logger.info("NGX data fetch and consolidation completed successfully")
        return True


if __name__ == "__main__":
    fetcher = NGXDataFetcher()
    success = fetcher.run()
    if success:
        print("Data fetching completed successfully!")
    else:
        print("Data fetching failed. Check logs for details.")