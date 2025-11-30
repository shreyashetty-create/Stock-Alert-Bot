import requests
import zipfile
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Stock

def generate_bhavcopy_url():
    today = datetime.today()
    url = today.strftime(
        "https://www.nseindia.com/content/historical/EQUITIES/%Y/%b/cm%d%b%Ybhav.csv.zip"
    )
    return url.upper()

def download_bhavcopy():
    url = generate_bhavcopy_url()
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    r = requests.get(url, headers=headers)
    open("bhav.zip", "wb").write(r.content)

    with zipfile.ZipFile("bhav.zip", "r") as zip_ref:
        zip_ref.extractall(".")

    df = pd.read_csv(f"cm{datetime.today().strftime('%d%b%Y').upper()}bhav.csv")
    return df

def check_stock_alerts():
    df = download_bhavcopy()
    db: Session = SessionLocal()

    stocks = db.query(Stock).all()

    for s in stocks:
        row = df[df["SYMBOL"] == s.symbol]

        if row.empty:
            continue

        close = float(row["CLOSE"].values[0])
        prev = float(row["PREVCLOSE"].values[0])

        change = ((close - prev) / prev) * 100

        if abs(change) >= s.threshold:
            print(f"ALERT: {s.symbol} moved {change:.2f}%")

    db.close()
