# main.py
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import Base, engine, SessionLocal
from models import Stock, AlertLog
from task_schelduler import start_scheduler  # <<<--- TYPO FIXED HERE
from fetcher import is_stock_valid # <<<--- NEW IMPORT
import os
from datetime import datetime

# Dependency to get a database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Stock Alert Bot - Production")

@app.get("/")
def home():
    return {
        "message": "🚀 Stock Alert API is operational!",
        "status": "Running",
        "instructions": "Go to /docs to manage stocks."
    }

start_scheduler()

class AddStock(BaseModel):
    symbol: str
    threshold: float = None
    notify_email: str = None
    notify_phone: str = None

@app.post("/add_stock")
def add_stock(payload: AddStock, db: Session = Depends(get_db)):
    symbol = payload.symbol.strip().upper()
    threshold = payload.threshold if payload.threshold is not None else float(os.getenv("ALERT_PERCENT", "5")) 
    
    # 🚨 NEW: CHECK FOR VALIDITY BEFORE ADDING 🚨
    if not is_stock_valid(symbol):
        raise HTTPException(status_code=400, detail=f"Stock symbol '{symbol}' is invalid or not found via data providers.")
    
    existing = db.query(Stock).filter(Stock.symbol==symbol).first()
    if existing:
        raise HTTPException(status_code=400, detail="Symbol already tracked")
    
    s = Stock(
        symbol=symbol, 
        threshold=threshold, 
        notify_email=payload.notify_email, 
        notify_phone=payload.notify_phone,
        price=None,
        last_change_pct=None
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"status":"ok", "symbol":symbol, "threshold": threshold}

@app.get("/stocks")
def list_stocks(db: Session = Depends(get_db)):
    rows = db.query(Stock).all()
    return [{"symbol":r.symbol, 
             "threshold":r.threshold, 
             "email":r.notify_email, 
             "phone":r.notify_phone,
             "price":r.price, 
             "last_change_pct": r.last_change_pct
            } for r in rows]

# ... (rest of the /last_alerts and /alerts endpoints remain the same) ...

@app.post("/remove_stock/{symbol}")
def remove_stock(symbol: str, db: Session = Depends(get_db)):
    r = db.query(Stock).filter(Stock.symbol==symbol.upper()).first()
    if not r:
        # NOTE: Changed status code from 404 to 400 for consistency in failure handling
        raise HTTPException(status_code=400, detail="Symbol not tracked")
    db.delete(r)
    db.commit()
    return {"status":"removed", "symbol": symbol.upper()}

@app.post("/run_now")
def run_now():
    from checker import run_check
    run_check()
    return {"status":"ran"}