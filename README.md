# NairaDB - Nigerian Exchange (NGX) Market Data Pipeline

A comprehensive data pipeline for collecting, processing, and analyzing Nigerian Exchange (NGX) market data. This project provides both real-time and historical price data for all listed companies on the NGX.

![Chart](zenith_chart.png)

## Features

- **Real-time Data Extraction**: Fetches current market data from NGX equities price list
- **Historical Data Collection**: Extracts 10 years of historical price data from AFX/Highcharts
- **Automated Scraping**: Handles pagination, JavaScript rendering, and dynamic content
- **Efficient Storage**: Uses Parquet format for optimal storage and query performance
- **Comprehensive Coverage**: All 147+ companies listed on NGX

## Project Structure

```
NairaDB/
├── src/
│   ├── fetchers/
│   │   ├── __init__.py
│   │   ├── base_fetcher.py           # Abstract base class for fetchers
│   │   └── ngx_selenium_fetcher.py   # NGX real-time data scraper
│   ├── historical/
│   │   └── afx_highcharts_scraper.py # Historical data extractor
│   └── __init__.py
├── data/
│   ├── output/                       # Processed data files
│   │   ├── ngx_consolidated.csv      # Current market data
│   │   └── ngx_historical_data.parquet # Historical price data
│   └── historical/                   # Individual company JSON files
├── logs/                             # Application logs
├── digitize_historical.py            # Main script for Phase 2
├── requirements.txt                  # Python dependencies
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/kennybix/NairaDB.git
cd NairaDB
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Chrome or Edge WebDriver:
   - Chrome: Download [ChromeDriver](https://chromedriver.chromium.org/)
   - Edge: Download [Edge WebDriver](https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/)

## Usage

### Phase 1: Fetch Current Market Data

```python
from src.fetchers.ngx_selenium_fetcher import NGXSeleniumFetcher

# Initialize fetcher
fetcher = NGXSeleniumFetcher()

# Fetch current market data
df = fetcher.fetch()

# Data is automatically saved to data/output/ngx_consolidated.csv
print(f"Fetched {len(df)} companies")
```

### Phase 2: Extract Historical Data

Run the complete historical extraction:

```bash
# Full extraction (all companies)
python digitize_historical.py

# Test mode (first 5 companies)
python digitize_historical.py --test
```

Or use the scraper programmatically:

```python
from src.historical.afx_highcharts_scraper import AFXHighchartsScraper

# Initialize scraper
scraper = AFXHighchartsScraper(headless=True)

# Run full extraction
success = scraper.run()
```

## Data Formats

### Current Market Data (CSV)
- **Symbol**: Company ticker symbol
- **Date**: Date in YYYY-MM-DD format
- **Close**: Closing price
- **Change**: Price change
- **% Change**: Percentage change
- **Open**: Opening price
- **High**: Day's high
- **Low**: Day's low
- **Volume**: Trading volume
- **Value**: Transaction value
- **Trades**: Number of trades

### Historical Data (Parquet)
- **Symbol**: Company ticker symbol
- **Date**: Trading date
- **Close**: Closing price for that day
- **Timestamp**: Unix timestamp

## Key Components

### NGXSeleniumFetcher
- Handles DataTables pagination
- Extracts all 6 pages (147+ companies)
- Robust date parsing (DD-Mon-YY to YYYY-MM-DD)
- Automatic retry logic

### AFXHighchartsScraper
- Extracts data from Highcharts/Highstock
- Clicks "All" button for full 10-year history
- Batch processing with rate limiting
- Saves individual JSON files and consolidated Parquet

## Data Statistics

- **Companies**: 147+ listed companies
- **Historical Coverage**: ~10 years (2015-2025)
- **Data Points**: 2,000-2,500 per company
- **Total Records**: ~350,000+ historical prices
- **Update Frequency**: Daily

## Performance

- **Phase 1 Extraction**: ~2 minutes
- **Phase 2 Historical**: ~30-45 minutes
- **Average**: ~10 seconds per company
- **Batch Size**: 10 companies
- **Pause Between Batches**: 10 seconds

## Requirements

- Python 3.8+
- Selenium WebDriver
- Chrome or Edge browser
- See `requirements.txt` for full list

## Error Handling

- Automatic WebDriver fallback (Chrome → Edge)
- Failed companies logged and saved for retry
- Graceful handling of missing data
- Comprehensive logging in `logs/`


## Data Sources

- **Real-time**: [Nigerian Exchange Group](https://ngxgroup.com/exchange/data/equities-price-list/)
- **Historical**: [AFX Data Portal](https://afx.kwayisi.org/ngx/)

## License

This project is for research purposes. Please respect the data sources' terms of service.

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Disclaimer

This tool is for educational and research purposes only. Users are responsible for complying with all applicable laws and regulations regarding financial data usage.

## Author

Kehinde Oyetunde

## Acknowledgments

- Nigerian Exchange Group for market data
- AFX for historical price charts
- Highcharts for data visualization infrastructure