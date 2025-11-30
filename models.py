# models.py
from sqlalchemy import Column, Integer, String, Float, DateTime
from database import Base
from datetime import datetime

class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, unique=True, index=True)
    threshold = Column(Float, default=5.0)  
    notify_email = Column(String)           
    notify_phone = Column(String)           
    name = Column(String) 
    price = Column(Float) 
    last_change_pct = Column(Float)
    

class AlertLog(Base):
    __tablename__ = "alert_logs"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True)
    percent = Column(Float, nullable=False)
    direction = Column(String, nullable=False)
    notified_to = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)