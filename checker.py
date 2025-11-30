# checker.py
from database import SessionLocal, engine
from models import Stock, AlertLog
from fetcher import find_latest_bhavcopy, fetch_close_from_yahoo
from notifier import send_email, send_sms
from datetime import datetime
import os
from sqlalchemy.orm import Session 

ALERT_PERCENT = float(os.getenv("ALERT_PERCENT", "5"))

def run_check():
    db: Session = SessionLocal() 
    print(f"--- Starting Stock Check @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    try:
        stocks = db.query(Stock).all()
        if not stocks:
            print("No tracked stocks.")
            return
        
        # 1. Fetch Bhavcopy Data (Optimized for performance)
        now = datetime.now()
        bhav_date, bhav_df = find_latest_bhavcopy(now)
        bhav_lookup = {}
        if bhav_df is not None:
            # map SYMBOL -> (CLOSE, PREVCLOSE)
            for _, r in bhav_df.iterrows():
                sym = str(r.get("SYMBOL", "")).upper()
                close = r.get("CLOSE")
                prev = r.get("PREVCLOSE") or r.get("PREV CLOSE") or r.get("PREV_CLOSE")
                try:
                    close_v = float(close) if close not in (None, "NA") else None
                except:
                    close_v = None
                try:
                    prev_v = float(prev) if prev not in (None, "NA") else None
                except:
                    prev_v = None
                bhav_lookup[sym] = (close_v, prev_v)

        # 2. Iterate and Check Stocks
        for s in stocks:
            sym = s.symbol.upper()
            close, prev = None, None
            
            # Try Bhavcopy Lookup
            base = sym.split(".")[0]
            if bhav_lookup.get(sym):
                close, prev = bhav_lookup.get(sym)
            elif bhav_lookup.get(base):
                close, prev = bhav_lookup.get(base)
            
            # Try Yahoo Fallback if Bhavcopy failed or config allows
            if (close is None or prev is None) and os.getenv("USE_YAHOO_FALLBACK","true").lower()=="true":
                yclose, yprev = fetch_close_from_yahoo(sym)
                if yclose and yprev:
                    close, prev = yclose, yprev
            
            if close is None or prev is None:
                print(f"[{sym}] Data not found, skipping.")
                # We still save the price/change as None/None if data isn't found
                s.price = None
                s.last_change_pct = None
                db.add(s) 
                continue
            
            # 3. Calculate Percentage Change
            try:
                pct = ((close - prev) / prev) * 100
            except Exception:
                print(f"[{sym}] Error calculating percentage change (Prev Close is zero?).")
                continue
                
            # 🚨 SAVE PRICE AND PERCENTAGE CHANGE TO THE DATABASE (for dashboard display) 🚨
            s.price = close
            s.last_change_pct = pct
            db.add(s) 

            # 4. Check Threshold and Alert
            direction = None
            stock_threshold = s.threshold if s.threshold is not None else ALERT_PERCENT 
            
            if pct >= stock_threshold:
                direction = "UP"
            elif pct <= -stock_threshold:
                direction = "DOWN"
            
            if direction:
                # Prepare alert message
                body = (
                    f"ALERT: {sym} {direction} {pct:.2f}%\n"
                    f"Close: {close}\n"
                    f"Prev: {prev}\n"
                    f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                )
                
                notified = []
                
                # Send Email
                if s.notify_email:
                    ok = send_email(s.notify_email, f"Stock Alert: {sym} {direction} {pct:.2f}%", body)
                    if ok: notified.append(f"Email:{s.notify_email}")
                
                # Send SMS
                if s.notify_phone:
                    sms_body = f"{sym} {direction} {pct:.2f}% @{close}"
                    ok = send_sms(s.notify_phone, sms_body)
                    if ok: notified.append(f"Phone:{s.notify_phone}")
                
                # Log Alert
                log = AlertLog(symbol=sym, percent=pct, direction=direction, notified_to=",".join(notified))
                db.add(log)
                
                print(f"Alert sent for {sym} -> {direction} {pct:.2f}% to {', '.join(notified)}")
            else:
                print(f"[{sym}] OK. Change: {pct:.2f}% (Below {stock_threshold}%)")
        
        # FINAL COMMIT: Commit all changes (price updates and alert logs)
        db.commit() 
        
    finally:
        db.close()
        print("--- Stock Check Complete ---")