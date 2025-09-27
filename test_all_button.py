#!/usr/bin/env python3
"""
Test clicking the 'All' button on Highcharts to get full historical data.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
import json
from pathlib import Path

def test_all_button(symbol="DANGCEM"):
    """Test clicking the All button to get full historical data."""

    clean_symbol = symbol.lower()
    url = f"https://afx.kwayisi.org/ngx/{clean_symbol}.html"

    print(f"\nTesting {symbol} at {url}")
    print("-" * 60)

    # Setup driver
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Comment out to see the browser
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")

    try:
        driver = webdriver.Chrome(options=chrome_options)
    except:
        from selenium.webdriver.edge.options import Options as EdgeOptions
        edge_options = EdgeOptions()
        driver = webdriver.Edge(options=edge_options)

    try:
        driver.get(url)

        # Wait for Highcharts to load
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return typeof Highcharts !== 'undefined'")
        )
        time.sleep(3)

        # Check initial data count
        initial_count = driver.execute_script("""
            if (Highcharts.charts && Highcharts.charts[0] && Highcharts.charts[0].series[0]) {
                return Highcharts.charts[0].series[0].data.length;
            }
            return 0;
        """)
        print(f"Initial data points: {initial_count}")

        # Look for range selector buttons
        print("\nLooking for range selector buttons...")

        # Method 1: Try to find buttons by text
        buttons = driver.find_elements(By.CSS_SELECTOR, "g.highcharts-button text, button, span.highcharts-button-box")
        print(f"Found {len(buttons)} button elements")

        # Method 2: Look for specific Highcharts range selector buttons
        range_buttons = driver.find_elements(By.CSS_SELECTOR, "g.highcharts-range-selector-buttons g.highcharts-button")
        print(f"Found {len(range_buttons)} range selector buttons")

        # Method 3: Use JavaScript to find and click the 'All' button
        print("\nTrying to click 'All' button via JavaScript...")
        result = driver.execute_script("""
            var chart = Highcharts.charts[0];
            if (!chart) {
                return 'No chart found';
            }

            // Method 1: Try to find buttons via DOM
            var allButtons = document.querySelectorAll('g.highcharts-button text tspan');
            console.log('Found', allButtons.length, 'button text elements');

            for (var i = 0; i < allButtons.length; i++) {
                console.log('Button text:', allButtons[i].textContent);
                if (allButtons[i].textContent === 'All' || allButtons[i].textContent === 'all') {
                    // Click the parent g element
                    var gElement = allButtons[i].parentElement.parentElement;
                    if (gElement && gElement.onclick) {
                        gElement.onclick();
                        return 'Clicked All button via DOM';
                    }
                }
            }

            // Method 2: Check all data in series
            console.log('Checking series data...');
            if (chart.series && chart.series[0]) {
                var serie = chart.series[0];
                console.log('Series has', serie.options.data.length, 'total data points');
                console.log('Currently showing', serie.data.length, 'points');

                // If there's more data available, show it all
                if (serie.options.data && serie.options.data.length > serie.data.length) {
                    // Set extremes to show all data
                    var allData = serie.options.data;
                    var minX = allData[0][0];
                    var maxX = allData[allData.length - 1][0];
                    chart.xAxis[0].setExtremes(minX, maxX);
                    return 'Set extremes to show all ' + allData.length + ' points';
                }
            }

            // Method 3: Direct setExtremes to null
            chart.xAxis[0].setExtremes(null, null);
            return 'Reset extremes to show all data';
        """)
        print(f"JavaScript result: {result}")

        # Wait for data to reload
        time.sleep(3)

        # Check new data count
        new_count = driver.execute_script("""
            if (Highcharts.charts && Highcharts.charts[0] && Highcharts.charts[0].series[0]) {
                return Highcharts.charts[0].series[0].data.length;
            }
            return 0;
        """)
        print(f"New data points: {new_count}")

        # Extract the full data - including ALL data from options
        print("\nExtracting full historical data...")
        full_data = driver.execute_script("""
            if (Highcharts.charts && Highcharts.charts[0] && Highcharts.charts[0].series[0]) {
                var serie = Highcharts.charts[0].series[0];
                var chart = Highcharts.charts[0];
                var data = [];

                // Try to get ALL data from series.options.data
                var allDataSource = null;
                if (serie.options && serie.options.data && serie.options.data.length > 0) {
                    console.log('Found', serie.options.data.length, 'points in serie.options.data');
                    allDataSource = serie.options.data;
                } else if (serie.xData && serie.yData) {
                    console.log('Found', serie.xData.length, 'points in xData/yData');
                    allDataSource = serie.xData.map(function(x, i) {
                        return [x, serie.yData[i]];
                    });
                } else {
                    console.log('Using visible data only:', serie.data.length, 'points');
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

                // Process all data if found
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
                }

                return {
                    symbol: arguments[0],
                    total_points: data.length,
                    visible_points: serie.data.length,
                    data: data,
                    first_date: data.length > 0 ? data[0].date : null,
                    last_date: data.length > 0 ? data[data.length - 1].date : null
                };
            }
            return null;
        """, symbol)

        if full_data:
            print(f"\nExtracted {full_data['total_points']} total data points")
            print(f"Visible points: {full_data['visible_points']}")
            print(f"Date range: {full_data['first_date']} to {full_data['last_date']}")

            # Calculate years of data
            if full_data['first_date'] and full_data['last_date']:
                from datetime import datetime
                start = datetime.strptime(full_data['first_date'], '%Y-%m-%d')
                end = datetime.strptime(full_data['last_date'], '%Y-%m-%d')
                years = (end - start).days / 365.25
                print(f"Years of data: {years:.1f}")

            # Save the data
            output_dir = Path("data/historical")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{clean_symbol}_full_history.json"

            with open(output_file, 'w') as f:
                json.dump(full_data, f, indent=2)

            print(f"\nFull data saved to {output_file}")

            # Show some sample data
            if full_data['data']:
                print("\nFirst 3 data points:")
                for point in full_data['data'][:3]:
                    print(f"  {point['date']}: {point['price']}")
                print("\nLast 3 data points:")
                for point in full_data['data'][-3:]:
                    print(f"  {point['date']}: {point['price']}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        driver.quit()
        print("\nDriver closed")


if __name__ == "__main__":
    # Test with a few companies
    test_companies = ["DANGCEM", "GTCO", "ZENITHBANK"]

    for company in test_companies:
        test_all_button(company)
        print("\n" + "=" * 60)