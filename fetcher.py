# fetcher.py
import yfinance as yf
import requests
import zipfile
import io
import pandas as pd
from datetime import datetime, timedelta
import os
import shutil

# --- Configuration ---
BHAVCOPY_URL_BASE = "https://archives.nseindia.com/content/historical/EQUITIES/"

# Function to get NSE Bhavcopy URL
def get_bhavcopy_url(target_date: datetime):
    year = target_date.strftime("%Y")
    month_abbr = target_date.strftime("%b").upper()
    day = target_date.strftime("%d")
    
    # Example URL format: https://archives.nseindia.com/content/historical/EQUITIES/2025/NOV/cm05NOV2025bhav.csv.zip
    filename = f"cm{day}{month_abbr}{year}bhav.csv.zip"
    return f"{BHAVCOPY_URL_BASE}{year}/{month_abbr}/{filename}", filename

def download_bhavcopy(url: str) -> bytes or None:
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            print(f"Successfully downloaded Bhavcopy from {url}")
            return response.content
        else:
            print(f"Failed to download Bhavcopy for {url}. Status: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error downloading Bhavcopy: {e}")
        return None

def find_latest_bhavcopy(start_date: datetime) -> tuple[datetime or None, pd.DataFrame or None]:
    
    # Look back up to 7 days
    for i in range(7):
        target_date = start_date - timedelta(days=i)
        
        # Skip weekends for NSE data unless it's a specific requirement
        if target_date.weekday() >= 5: # 5 is Saturday, 6 is Sunday
            continue

        url, filename = get_bhavcopy_url(target_date)
        zip_content = download_bhavcopy(url)

        if zip_content:
            try:
                with zipfile.ZipFile(io.BytesIO(zip_content)) as z:
                    csv_filename = z.namelist()[0]
                    with z.open(csv_filename) as f:
                        df = pd.read_csv(f)
                        print(f"Successfully loaded Bhavcopy for {target_date.strftime('%Y-%m-%d')}.")
                        
                        # Clean columns by stripping whitespace
                        df.columns = [c.strip() for c in df.columns]
                        return target_date, df
            except Exception as e:
                print(f"Error processing Bhavcopy zip/CSV for {target_date}: {e}")
                
    print("Failed to find any recent Bhavcopy file.")
    return None, None

# Function to fetch close price from Yahoo Finance
def fetch_close_from_yahoo(symbol: str) -> tuple[float or None, float or None]:
    try:
        ticker = yf.Ticker(symbol)
        # Fetch 2 trading days to get Today's Close and Yesterday's Close
        history = ticker.history(period="2d")
        
        if history.empty or len(history) < 2:
            print(f"[{symbol}] Data not found via Yahoo.")
            return None, None

        # Get the latest close (current) and the previous close
        current_close = history['Close'].iloc[-1]
        previous_close = history['Close'].iloc[-2]
        
        print(f"[{symbol}] Data fetched via Yahoo fallback.")
        return float(current_close), float(previous_close)
        
    except Exception as e:
        print(f"[{symbol}] Error fetching data from Yahoo: {e}")
        return None, None

# 🚨 NEW FUNCTION FOR STOCK VALIDATION 🚨
def is_stock_valid(symbol: str) -> bool:
    """Checks if a stock symbol exists by fetching data from Yahoo Finance."""
    try:
        # Fetch data for the last 1 day. If successful and history is not empty, the symbol is valid.
        ticker = yf.Ticker(symbol)
        history = ticker.history(period="1d")
        
        # If the dataframe is not empty, the symbol is usually valid
        if not history.empty:
            return True
        else:
            return False
            
    except Exception as e:
        # yfinance raises an exception for connection errors or severe data issues
        print(f"Validation error for {symbol}: {e}")
        return False