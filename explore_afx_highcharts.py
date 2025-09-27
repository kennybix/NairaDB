#!/usr/bin/env python3
"""
Explore AFX website using Selenium to find and extract Highcharts/Highstock data.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
import json
from pathlib import Path

def setup_driver(headless=False):
    """Setup Chrome driver."""
    chrome_options = Options()

    if headless:
        chrome_options.add_argument("--headless")

    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")

    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except:
        # Try Edge as fallback
        from selenium.webdriver.edge.options import Options as EdgeOptions
        edge_options = EdgeOptions()
        if headless:
            edge_options.add_argument("--headless")
        return webdriver.Edge(options=edge_options)

def explore_highcharts(symbol):
    """Explore a company page for Highcharts data."""

    # Clean symbol
    clean_symbol = symbol.split('[')[0].strip().lower()
    url = f"https://afx.kwayisi.org/ngx/{clean_symbol}.html"

    print(f"\nExploring {symbol} at {url}")
    print("-" * 60)

    driver = setup_driver(headless=False)  # Set to False to see what's happening

    try:
        driver.get(url)
        time.sleep(5)  # Wait for JavaScript to load

        # Check for Highcharts
        highcharts_found = False

        # Method 1: Check for Highcharts container
        try:
            chart_containers = driver.find_elements(By.CSS_SELECTOR, "[class*='highcharts'], [id*='highcharts'], [data-highcharts-chart]")
            if chart_containers:
                print(f"Found {len(chart_containers)} Highcharts containers")
                highcharts_found = True
                for container in chart_containers:
                    print(f"  Container ID: {container.get_attribute('id')}")
                    print(f"  Container Class: {container.get_attribute('class')}")
        except:
            pass

        # Method 2: Check for SVG elements (charts are usually rendered as SVG)
        try:
            svg_elements = driver.find_elements(By.TAG_NAME, "svg")
            if svg_elements:
                print(f"Found {len(svg_elements)} SVG elements (potential charts)")
                for svg in svg_elements:
                    parent = svg.find_element(By.XPATH, "..")
                    print(f"  SVG parent class: {parent.get_attribute('class')}")
        except:
            pass

        # Method 3: Execute JavaScript to find Highcharts
        try:
            # Check if Highcharts is loaded
            highcharts_exists = driver.execute_script("return typeof Highcharts !== 'undefined';")
            if highcharts_exists:
                print("Highcharts library is loaded on the page!")
                highcharts_found = True

                # Get all charts
                charts_data = driver.execute_script("""
                    if (typeof Highcharts !== 'undefined' && Highcharts.charts) {
                        var chartsInfo = [];
                        Highcharts.charts.forEach(function(chart, index) {
                            if (chart) {
                                var info = {
                                    index: index,
                                    title: chart.title ? chart.title.textStr : 'No title',
                                    series_count: chart.series ? chart.series.length : 0,
                                    series_names: []
                                };

                                if (chart.series) {
                                    chart.series.forEach(function(serie) {
                                        info.series_names.push(serie.name || 'Unnamed');
                                    });
                                }

                                // Try to get data from first series
                                if (chart.series && chart.series[0] && chart.series[0].data) {
                                    info.data_points = chart.series[0].data.length;
                                    // Get first and last data points
                                    var firstPoint = chart.series[0].data[0];
                                    var lastPoint = chart.series[0].data[chart.series[0].data.length - 1];

                                    if (firstPoint && firstPoint.x) {
                                        info.first_date = new Date(firstPoint.x).toISOString();
                                    }
                                    if (lastPoint && lastPoint.x) {
                                        info.last_date = new Date(lastPoint.x).toISOString();
                                    }
                                }

                                chartsInfo.push(info);
                            }
                        });
                        return chartsInfo;
                    }
                    return null;
                """)

                if charts_data:
                    print(f"\nFound {len(charts_data)} Highcharts charts:")
                    for chart in charts_data:
                        print(f"\n  Chart {chart['index']}:")
                        print(f"    Title: {chart['title']}")
                        print(f"    Series: {chart['series_count']} - {chart['series_names']}")
                        if 'data_points' in chart:
                            print(f"    Data points: {chart['data_points']}")
                        if 'first_date' in chart:
                            print(f"    Date range: {chart['first_date']} to {chart.get('last_date', 'N/A')}")

                # Try to extract actual data
                print("\nAttempting to extract full data...")
                full_data = driver.execute_script("""
                    if (typeof Highcharts !== 'undefined' && Highcharts.charts) {
                        var allData = [];
                        Highcharts.charts.forEach(function(chart, chartIndex) {
                            if (chart && chart.series) {
                                chart.series.forEach(function(serie, serieIndex) {
                                    if (serie.data && serie.data.length > 0) {
                                        var serieData = {
                                            chart_index: chartIndex,
                                            serie_index: serieIndex,
                                            name: serie.name || 'Price',
                                            data: []
                                        };

                                        serie.data.forEach(function(point) {
                                            if (point.x !== undefined && point.y !== undefined) {
                                                serieData.data.push({
                                                    date: new Date(point.x).toISOString().split('T')[0],
                                                    timestamp: point.x,
                                                    value: point.y
                                                });
                                            }
                                        });

                                        if (serieData.data.length > 0) {
                                            allData.push(serieData);
                                        }
                                    }
                                });
                            }
                        });
                        return allData;
                    }
                    return null;
                """)

                if full_data:
                    print(f"\nExtracted data from {len(full_data)} series")
                    for serie in full_data:
                        print(f"  Series '{serie['name']}': {len(serie['data'])} points")
                        if serie['data']:
                            print(f"    First: {serie['data'][0]['date']} = {serie['data'][0]['value']}")
                            print(f"    Last: {serie['data'][-1]['date']} = {serie['data'][-1]['value']}")

                    # Save the data
                    output_dir = Path("data/historical")
                    output_dir.mkdir(parents=True, exist_ok=True)
                    output_file = output_dir / f"{clean_symbol}_highcharts_data.json"

                    with open(output_file, 'w') as f:
                        json.dump(full_data, f, indent=2)

                    print(f"\nData saved to {output_file}")
                    return full_data

        except Exception as e:
            print(f"Error checking Highcharts: {e}")

        # Method 4: Look for canvas elements (alternative chart libraries)
        try:
            canvas_elements = driver.find_elements(By.TAG_NAME, "canvas")
            if canvas_elements:
                print(f"Found {len(canvas_elements)} canvas elements (potential charts)")
        except:
            pass

        # Method 5: Check page source for chart data
        if not highcharts_found:
            page_source = driver.page_source
            if 'Highcharts' in page_source or 'highcharts' in page_source:
                print("Highcharts reference found in page source")
            if 'chart' in page_source.lower():
                print("Chart references found in page source")

        # Save page source for debugging
        debug_dir = Path("data/debug")
        debug_dir.mkdir(parents=True, exist_ok=True)
        with open(debug_dir / f"{clean_symbol}_page.html", 'w', encoding='utf-8') as f:
            f.write(driver.page_source)
        print(f"\nPage source saved to data/debug/{clean_symbol}_page.html")

    except Exception as e:
        print(f"Error exploring page: {e}")

    finally:
        driver.quit()


def main():
    """Main function."""
    # Test with a few companies
    test_companies = ["DANGCEM", "GTCO", "ACCESSCORP"]

    for company in test_companies:
        data = explore_highcharts(company)
        if data:
            print(f"\n{'='*60}")
            print(f"Successfully extracted data for {company}")
            print(f"{'='*60}")
        time.sleep(2)  # Be polite to the server


if __name__ == "__main__":
    main()