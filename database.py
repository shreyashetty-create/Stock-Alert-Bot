# database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base # <-- Ensure declarative_base is here
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "stocks.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

# Add check_same_thread=False for SQLite with FastAPI/Uvicorn
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()