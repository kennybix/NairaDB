#!/usr/bin/env python3
"""
Create sample NGX data for testing the pipeline.
This simulates the data structure expected from NGX.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path

def create_sample_ngx_data():
    """Create realistic sample NGX equities data."""

    # Sample Nigerian companies
    companies = [
        {'Symbol': 'DANGCEM', 'Company': 'Dangote Cement Plc', 'Sector': 'Industrial Goods'},
        {'Symbol': 'GTCO', 'Company': 'Guaranty Trust Holding Company Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'ZENITHBANK', 'Company': 'Zenith Bank Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'MTNN', 'Company': 'MTN Nigeria Communications Plc', 'Sector': 'ICT'},
        {'Symbol': 'AIRTELAFRI', 'Company': 'Airtel Africa Plc', 'Sector': 'ICT'},
        {'Symbol': 'NESTLE', 'Company': 'Nestle Nigeria Plc', 'Sector': 'Consumer Goods'},
        {'Symbol': 'BUACEMENT', 'Company': 'BUA Cement Plc', 'Sector': 'Industrial Goods'},
        {'Symbol': 'ACCESSCORP', 'Company': 'Access Holdings Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'FBNH', 'Company': 'FBN Holdings Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'SEPLAT', 'Company': 'Seplat Energy Plc', 'Sector': 'Oil & Gas'},
        {'Symbol': 'TRANSCORP', 'Company': 'Transnational Corporation Plc', 'Sector': 'Conglomerates'},
        {'Symbol': 'WAPCO', 'Company': 'Lafarge Africa Plc', 'Sector': 'Industrial Goods'},
        {'Symbol': 'UBA', 'Company': 'United Bank for Africa Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'STERLNBANK', 'Company': 'Sterling Bank Plc', 'Sector': 'Financial Services'},
        {'Symbol': 'FLOURMILL', 'Company': 'Flour Mills of Nigeria Plc', 'Sector': 'Consumer Goods'},
        {'Symbol': 'NB', 'Company': 'Nigerian Breweries Plc', 'Sector': 'Consumer Goods'},
        {'Symbol': 'GUINNESS', 'Company': 'Guinness Nigeria Plc', 'Sector': 'Consumer Goods'},
        {'Symbol': 'OANDO', 'Company': 'Oando Plc', 'Sector': 'Oil & Gas'},
        {'Symbol': 'CADBURY', 'Company': 'Cadbury Nigeria Plc', 'Sector': 'Consumer Goods'},
        {'Symbol': 'PRESCO', 'Company': 'Presco Plc', 'Sector': 'Agriculture'}
    ]

    # Generate sample price data for each company
    data_rows = []
    base_date = datetime.now() - timedelta(days=30)

    for company in companies:
        # Generate multiple days of data for each company
        for i in range(30):
            trade_date = base_date + timedelta(days=i)

            # Generate realistic price movements
            base_price = np.random.uniform(10, 500)

            row = {
                'Symbol': company['Symbol'],
                'Company': company['Company'],
                'Sector': company['Sector'],
                'Trade_Date': trade_date.strftime('%Y-%m-%d'),
                'Open': round(base_price + np.random.uniform(-5, 5), 2),
                'High': round(base_price + np.random.uniform(0, 10), 2),
                'Low': round(base_price + np.random.uniform(-10, 0), 2),
                'Close': round(base_price + np.random.uniform(-5, 5), 2),
                'Volume': int(np.random.uniform(100000, 10000000)),
                'Value': round(np.random.uniform(1000000, 100000000), 2),
                'Deals': int(np.random.uniform(100, 5000)),
                '52_Week_High': round(base_price + np.random.uniform(10, 50), 2),
                '52_Week_Low': round(base_price + np.random.uniform(-50, -10), 2),
                'YTD_Change_%': round(np.random.uniform(-30, 50), 2),
                'Market_Cap_Millions': round(np.random.uniform(10000, 500000), 2)
            }
            data_rows.append(row)

    # Create DataFrame
    df = pd.DataFrame(data_rows)

    # Save data
    output_dir = Path("data/output")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save as consolidated CSV
    csv_file = output_dir / "ngx_consolidated.csv"
    df.to_csv(csv_file, index=False)
    print(f"Sample data saved to {csv_file}")

    # Save companies list
    companies_list = df['Symbol'].unique().tolist()
    companies_file = output_dir / "companies_list.json"
    with open(companies_file, 'w') as f:
        json.dump(companies_list, f, indent=2)
    print(f"Companies list saved to {companies_file}")

    # Save to raw directory as well
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / f"ngx_raw_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df.to_csv(raw_file, index=False)
    print(f"Raw backup saved to {raw_file}")

    return df

def print_data_summary(df):
    """Print summary of the created data."""
    print("\n" + "=" * 60)
    print("SAMPLE DATA SUMMARY")
    print("=" * 60)
    print(f"Total records: {len(df)}")
    print(f"Unique companies: {df['Symbol'].nunique()}")
    print(f"Date range: {df['Trade_Date'].min()} to {df['Trade_Date'].max()}")
    print(f"Sectors: {', '.join(df['Sector'].unique())}")
    print("\nTop 5 companies by market cap:")
    top_companies = df.groupby('Symbol')['Market_Cap_Millions'].mean().sort_values(ascending=False).head()
    for symbol, market_cap in top_companies.items():
        print(f"  {symbol}: NGN {market_cap:,.0f}M")
    print("=" * 60)

if __name__ == "__main__":
    print("Creating sample NGX data for testing...")
    df = create_sample_ngx_data()
    print_data_summary(df)
    print("\nSample data creation completed successfully!")