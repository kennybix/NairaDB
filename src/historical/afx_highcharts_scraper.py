#!/usr/bin/env python3
"""
AFX Highcharts Historical Data Scraper
Extracts historical price data from Highcharts on AFX website for all NGX companies.
"""

import json
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from tqdm import tqdm

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/afx_historical_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AFXHighchartsScraper:
    """Scraper for AFX Highcharts historical data."""

    def __init__(self, data_dir: str = "data", headless: bool = True):
        self.data_dir = Path(data_dir)
        self.historical_dir = self.data_dir / "historical"
        self.output_dir = self.data_dir / "output"
        self.headless = headless

        for dir_path in [self.historical_dir, self.output_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        self.driver = None
        self.all_historical_data = []

    def setup_driver(self):
        """Setup Chrome/Edge driver."""
        chrome_options = Options()

        if self.headless:
            chrome_options.add_argument("--headless")

        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome driver initialized")
        except:
            try:
                from selenium.webdriver.edge.options import Options as EdgeOptions
                edge_options = EdgeOptions()
                if self.headless:
                    edge_options.add_argument("--headless")
                edge_options.add_argument("--no-sandbox")
                self.driver = webdriver.Edge(options=edge_options)
                logger.info("Edge driver initialized")
            except Exception as e:
                logger.error(f"Failed to initialize driver: {e}")
                raise

    def extract_highcharts_data(self, symbol: str) -> Optional[Dict]:
        """Extract Highcharts data for a single company."""
        clean_symbol = symbol.split('[')[0].strip().lower()
        url = f"https://afx.kwayisi.org/ngx/{clean_symbol}.html"

        try:
            logger.info(f"Fetching {symbol} from {url}")
            self.driver.get(url)

            # Wait for Highcharts to load
            WebDriverWait(self.driver, 10).until(
                lambda driver: driver.execute_script("return typeof Highcharts !== 'undefined'")
            )
            time.sleep(3)  # Additional wait for data to load

            # Click "All" button to get full historical data
            self.driver.execute_script("""
                var chart = Highcharts.charts[0];
                if (chart) {
                    // Set extremes to show all data
                    chart.xAxis[0].setExtremes(null, null);
                }
            """)
            time.sleep(2)  # Wait for chart to update

            # Extract ALL data using JavaScript - including full history
            chart_data = self.driver.execute_script("""
                if (typeof Highcharts !== 'undefined' && Highcharts.charts && Highcharts.charts[0]) {
                    var serie = Highcharts.charts[0].series[0];
                    var data = [];

                    // Try to get ALL data from series.options.data (contains full history)
                    var allDataSource = null;
                    if (serie.options && serie.options.data && serie.options.data.length > 0) {
                        allDataSource = serie.options.data;
                    } else if (serie.xData && serie.yData) {
                        allDataSource = serie.xData.map(function(x, i) {
                            return [x, serie.yData[i]];
                        });
                    }

                    // Process all data
                    if (allDataSource) {
                        allDataSource.forEach(function(point) {
                            var x, y;
                            if (Array.isArray(point)) {
                                x = point[0];
                                y = point[1];
                            } else if (point && typeof point === 'object') {
                                x = point.x || point[0];
                                y = point.y || point[1];
                            }

                            if (x !== undefined && y !== undefined) {
                                data.push({
                                    date: new Date(x).toISOString().split('T')[0],
                                    timestamp: x,
                                    price: y
                                });
                            }
                        });
                    } else {
                        // Fallback to visible data
                        serie.data.forEach(function(point) {
                            if (point.x !== undefined && point.y !== undefined) {
                                data.push({
                                    date: new Date(point.x).toISOString().split('T')[0],
                                    timestamp: point.x,
                                    price: point.y
                                });
                            }
                        });
                    }

                    return {
                        symbol: arguments[0],
                        data_points: data.length,
                        data: data,
                        first_date: data.length > 0 ? data[0].date : null,
                        last_date: data.length > 0 ? data[data.length - 1].date : null
                    };
                }
                return null;
            """, symbol)

            if chart_data and chart_data['data_points'] > 0:
                logger.info(f"  Extracted {chart_data['data_points']} data points for {symbol}")
                logger.info(f"  Date range: {chart_data.get('first_date', 'N/A')} to {chart_data.get('last_date', 'N/A')}")

                # Save individual company data
                company_file = self.historical_dir / f"{clean_symbol}_history.json"
                with open(company_file, 'w') as f:
                    json.dump(chart_data, f, indent=2)

                return chart_data
            else:
                logger.warning(f"  No data found for {symbol}")
                return None

        except Exception as e:
            logger.error(f"  Error extracting data for {symbol}: {e}")
            return None

    def process_to_dataframe(self, historical_data: List[Dict]) -> pd.DataFrame:
        """Convert historical data to pandas DataFrame."""
        all_rows = []

        for company_data in historical_data:
            symbol = company_data['symbol']
            for point in company_data['data']:
                all_rows.append({
                    'Symbol': symbol,
                    'Date': point['date'],
                    'Close': point['price'],
                    'Timestamp': point['timestamp']
                })

        df = pd.DataFrame(all_rows)

        # Sort by symbol and date
        df = df.sort_values(['Symbol', 'Date'])

        # Convert Date to datetime
        df['Date'] = pd.to_datetime(df['Date'])

        return df

    def save_to_parquet(self, df: pd.DataFrame):
        """Save DataFrame to Parquet format."""
        output_file = self.output_dir / "ngx_historical_data.parquet"

        # Convert to PyArrow table for better compression
        table = pa.Table.from_pandas(df)

        # Write with compression
        pq.write_table(table, output_file, compression='snappy')

        logger.info(f"Historical data saved to {output_file}")
        logger.info(f"  Total records: {len(df)}")
        logger.info(f"  Unique companies: {df['Symbol'].nunique()}")
        logger.info(f"  Date range: {df['Date'].min()} to {df['Date'].max()}")

        # Also save as CSV for easy viewing
        csv_file = self.output_dir / "ngx_historical_data.csv"
        df.to_csv(csv_file, index=False)
        logger.info(f"CSV version saved to {csv_file}")

    def scrape_all_companies(self, companies_list: List[str], batch_size: int = 10):
        """Scrape historical data for all companies."""
        logger.info(f"Starting to scrape {len(companies_list)} companies")

        successful = 0
        failed = []

        # Process in batches to avoid overwhelming the server
        for i in tqdm(range(0, len(companies_list), batch_size), desc="Batches"):
            batch = companies_list[i:i+batch_size]

            for symbol in tqdm(batch, desc=f"Batch {i//batch_size + 1}", leave=False):
                data = self.extract_highcharts_data(symbol)

                if data:
                    self.all_historical_data.append(data)
                    successful += 1
                else:
                    failed.append(symbol)

                # Be polite to the server
                time.sleep(2)

            # Longer pause between batches
            if i + batch_size < len(companies_list):
                logger.info(f"Completed batch {i//batch_size + 1}, pausing...")
                time.sleep(10)

        logger.info(f"Scraping complete: {successful} successful, {len(failed)} failed")

        if failed:
            logger.warning(f"Failed companies: {failed}")
            # Save failed list for retry
            failed_file = self.historical_dir / "failed_companies.json"
            with open(failed_file, 'w') as f:
                json.dump(failed, f, indent=2)

        return self.all_historical_data

    def cleanup(self):
        """Clean up resources."""
        if self.driver:
            self.driver.quit()
            logger.info("Driver closed")

    def run(self, companies_file: str = None):
        """Main execution method."""
        try:
            # Load companies list
            if companies_file is None:
                companies_file = self.data_dir / "output" / "companies_list.json"

            with open(companies_file, 'r') as f:
                companies = json.load(f)

            logger.info(f"Loaded {len(companies)} companies")

            # Setup driver
            self.setup_driver()

            # Scrape all companies
            historical_data = self.scrape_all_companies(companies)

            if historical_data:
                # Convert to DataFrame
                df = self.process_to_dataframe(historical_data)

                # Save to Parquet
                self.save_to_parquet(df)

                # Print summary statistics
                print("\n" + "=" * 60)
                print("HISTORICAL DATA EXTRACTION SUMMARY")
                print("=" * 60)
                print(f"Companies processed: {len(historical_data)}")
                print(f"Total data points: {len(df)}")
                print(f"Date range: {df['Date'].min().date()} to {df['Date'].max().date()}")
                print(f"Average data points per company: {len(df) / df['Symbol'].nunique():.0f}")
                print("=" * 60)

                return True
            else:
                logger.error("No historical data extracted")
                return False

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return False

        finally:
            self.cleanup()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Scrape NGX historical data from AFX")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--test", action="store_true", help="Test with first 5 companies only")
    args = parser.parse_args()

    scraper = AFXHighchartsScraper(headless=args.headless)

    if args.test:
        # Test mode - only process first 5 companies
        companies_file = Path("data/output/companies_list.json")
        with open(companies_file, 'r') as f:
            companies = json.load(f)[:5]

        test_file = Path("data/historical/test_companies.json")
        with open(test_file, 'w') as f:
            json.dump(companies, f)

        success = scraper.run(test_file)
    else:
        success = scraper.run()

    if success:
        print("\n[SUCCESS] Historical data extraction completed!")
    else:
        print("\n[FAILED] Historical data extraction failed.")