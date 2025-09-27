#!/usr/bin/env python3
"""
NGX Selenium Fetcher - Uses Selenium to scrape JavaScript-rendered NGX equities data.
This handles dynamic content that requires JavaScript execution.
"""

import os
import logging
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict
import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ngx_selenium_fetcher.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class NGXSeleniumFetcher:
    """Fetches NGX equities data using Selenium for JavaScript-rendered content."""

    def __init__(self, data_dir: str = "data", headless: bool = True):
        self.url = "https://ngxgroup.com/exchange/data/equities-price-list/"
        self.data_dir = Path(data_dir)
        self.raw_dir = self.data_dir / "raw"
        self.processed_dir = self.data_dir / "processed"
        self.output_dir = self.data_dir / "output"
        self.headless = headless

        for dir_path in [self.raw_dir, self.processed_dir, self.output_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        self.driver = None

    def setup_driver(self):
        """Setup Chrome driver with appropriate options."""
        chrome_options = Options()

        if self.headless:
            chrome_options.add_argument("--headless")

        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

        # Disable images for faster loading
        prefs = {"profile.managed_default_content_settings.images": 2}
        chrome_options.add_experimental_option("prefs", prefs)

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            logger.info("Attempting to use Edge driver as fallback...")
            try:
                from selenium.webdriver.edge.options import Options as EdgeOptions
                edge_options = EdgeOptions()
                if self.headless:
                    edge_options.add_argument("--headless")
                edge_options.add_argument("--no-sandbox")
                edge_options.add_argument("--disable-dev-shm-usage")
                self.driver = webdriver.Edge(options=edge_options)
                logger.info("Edge driver initialized successfully")
            except Exception as e2:
                logger.error(f"Failed to initialize Edge driver: {e2}")
                raise

    def wait_for_table_load(self, timeout: int = 30) -> bool:
        """Wait for the data table to load on the page."""
        try:
            # Wait for table to be present
            table_selector = "table.table, table#equities-table, table[class*='price'], div.table-responsive table, table.dataTable"
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, table_selector))
            )
            logger.info("Table element found on page")

            # Additional wait for data to populate
            time.sleep(3)

            # Check for DataTables info
            try:
                info_elements = self.driver.find_elements(By.CSS_SELECTOR, ".dataTables_info")
                if info_elements:
                    info_text = info_elements[0].text
                    logger.info(f"DataTables info: {info_text}")
            except:
                pass

            return True

        except TimeoutException:
            logger.warning(f"Table did not load within {timeout} seconds")
            return False

    def extract_table_data(self) -> Optional[pd.DataFrame]:
        """Extract table data from the loaded page."""
        try:
            # Get page source after JavaScript execution
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')

            # Find all tables on the page
            tables = soup.find_all('table')

            if not tables:
                logger.warning("No tables found on page")
                return None

            all_data = []

            for table_idx, table in enumerate(tables):
                logger.info(f"Processing table {table_idx + 1}")

                # Try to extract headers
                headers = []
                thead = table.find('thead')
                if thead:
                    header_row = thead.find('tr')
                    if header_row:
                        headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
                        logger.info(f"Headers found: {headers[:5]}...")

                # Extract data rows
                tbody = table.find('tbody') or table
                rows = tbody.find_all('tr')

                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if cells:
                        row_data = [cell.get_text(strip=True) for cell in cells]

                        # If we have headers, create a dict
                        if headers and len(headers) == len(row_data):
                            row_dict = dict(zip(headers, row_data))
                            all_data.append(row_dict)
                        else:
                            # Store as list if no headers
                            all_data.append(row_data)

            if not all_data:
                logger.warning("No data rows found in tables")
                return None

            # Convert to DataFrame
            if all_data and isinstance(all_data[0], dict):
                df = pd.DataFrame(all_data)
            else:
                df = pd.DataFrame(all_data)

            logger.info(f"Extracted {len(df)} rows of data")
            return df

        except Exception as e:
            logger.error(f"Error extracting table data: {e}")
            return None

    def handle_pagination(self) -> List[pd.DataFrame]:
        """Handle pagination if present on the page (DataTables pagination)."""
        all_dfs = []
        page = 1
        max_pages = 10  # Safety limit

        while page <= max_pages:
            logger.info(f"Processing page {page}")

            # Extract data from current page
            df = self.extract_table_data()
            if df is not None and not df.empty:
                all_dfs.append(df)
                logger.info(f"Page {page}: Extracted {len(df)} rows")

            # Check for next page button (DataTables specific)
            try:
                # DataTables pagination selectors
                next_selectors = [
                    "a.paginate_button.next:not(.disabled)",  # DataTables next button
                    ".dataTables_paginate .paginate_button.next:not(.disabled)",
                    "#DataTables_Table_0_next:not(.disabled)",
                    "a#DataTables_Table_0_next",
                    ".paging_full_numbers .next:not(.disabled)",
                    "li.paginate_button.next:not(.disabled) a",
                    ".dataTables_wrapper .dataTables_paginate .paginate_button.next"
                ]

                next_found = False

                # First try DataTables specific selectors
                for selector in next_selectors:
                    try:
                        next_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                        if next_elements:
                            next_btn = next_elements[0]
                            # Check if button is not disabled
                            if "disabled" not in next_btn.get_attribute("class") and next_btn.is_enabled():
                                # Scroll to element
                                self.driver.execute_script("arguments[0].scrollIntoView(true);", next_btn)
                                time.sleep(1)
                                # Click using JavaScript
                                self.driver.execute_script("arguments[0].click();", next_btn)
                                next_found = True
                                logger.info(f"Clicked next button for page {page + 1}")
                                time.sleep(3)  # Wait for new page to load
                                break
                    except Exception as e:
                        continue

                # If DataTables selectors don't work, try generic pagination
                if not next_found:
                    try:
                        # Look for numbered page buttons
                        page_buttons = self.driver.find_elements(By.CSS_SELECTOR, ".paginate_button:not(.current):not(.previous):not(.next)")
                        for btn in page_buttons:
                            if btn.text == str(page + 1):
                                self.driver.execute_script("arguments[0].scrollIntoView(true);", btn)
                                time.sleep(1)
                                self.driver.execute_script("arguments[0].click();", btn)
                                next_found = True
                                logger.info(f"Clicked page button {page + 1}")
                                time.sleep(3)
                                break
                    except:
                        pass

                if not next_found:
                    logger.info(f"No more pages found after page {page}")
                    break

                page += 1

            except Exception as e:
                logger.info(f"Pagination handling error: {e}")
                break

        logger.info(f"Total pages processed: {page}")
        return all_dfs

    def fetch_data(self) -> Optional[pd.DataFrame]:
        """Main method to fetch data from NGX website."""
        try:
            logger.info(f"Navigating to {self.url}")
            self.driver.get(self.url)

            # Wait for table to load
            if not self.wait_for_table_load():
                logger.error("Table failed to load")
                return None

            # Handle pagination and extract all data
            all_dfs = self.handle_pagination()

            if not all_dfs:
                # Try single page extraction
                df = self.extract_table_data()
                if df is not None:
                    all_dfs = [df]

            if not all_dfs:
                logger.error("No data extracted")
                return None

            # Combine all dataframes
            combined_df = pd.concat(all_dfs, ignore_index=True)

            # Save raw HTML for debugging
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            html_file = self.raw_dir / f"ngx_selenium_page_{timestamp}.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(self.driver.page_source)
            logger.info(f"Page HTML saved to {html_file}")

            return combined_df

        except Exception as e:
            logger.error(f"Error fetching data: {e}")
            return None

    def standardize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize the scraped data."""
        # Clean column names
        df.columns = df.columns.str.strip().str.replace(' ', '_')

        # Standardize date columns
        date_columns = [col for col in df.columns if 'date' in col.lower()]
        for col in date_columns:
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%Y-%m-%d')
            except:
                pass

        # Convert numeric columns
        numeric_columns = ['Open', 'High', 'Low', 'Close', 'Volume', 'Value', 'Deals']
        for col in numeric_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col].str.replace(',', ''), errors='coerce')

        return df

    def save_data(self, df: pd.DataFrame):
        """Save the fetched data."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save raw data
        raw_file = self.raw_dir / f"ngx_selenium_raw_{timestamp}.csv"
        df.to_csv(raw_file, index=False)
        logger.info(f"Raw data saved to {raw_file}")

        # Save consolidated data
        consolidated_file = self.output_dir / "ngx_consolidated.csv"
        df.to_csv(consolidated_file, index=False)
        logger.info(f"Consolidated data saved to {consolidated_file}")

        # Extract companies list
        symbol_columns = ['Symbol', 'SYMBOL', 'Ticker', 'Company']
        for col in symbol_columns:
            if col in df.columns:
                companies = df[col].dropna().unique().tolist()
                companies_file = self.output_dir / "companies_list.json"
                with open(companies_file, 'w') as f:
                    json.dump(companies, f, indent=2)
                logger.info(f"Companies list saved to {companies_file}")
                break

    def cleanup(self):
        """Clean up resources."""
        if self.driver:
            self.driver.quit()
            logger.info("Driver closed")

    def run(self) -> bool:
        """Main execution method."""
        logger.info("Starting NGX Selenium data fetch")

        try:
            self.setup_driver()

            df = self.fetch_data()
            if df is None or df.empty:
                logger.error("No data fetched")
                return False

            df = self.standardize_data(df)
            self.save_data(df)

            logger.info(f"Successfully fetched {len(df)} records")
            return True

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return False

        finally:
            self.cleanup()


if __name__ == "__main__":
    # Note: Selenium requires Chrome/Edge driver to be installed
    print("Note: This script requires Chrome or Edge browser and appropriate driver installed.")
    print("Install with: pip install selenium webdriver-manager")
    print("")

    fetcher = NGXSeleniumFetcher(headless=False)  # Set to False to see browser
    success = fetcher.run()

    if success:
        print("\n[SUCCESS] Selenium data fetching completed!")
    else:
        print("\n[FAILED] Selenium data fetching failed. Check logs.")