# scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone
from checker import run_check
import os

IST = timezone("Asia/Kolkata")
HOUR = int(os.getenv("CHECK_HOUR", "17"))
MIN = int(os.getenv("CHECK_MINUTE", "0"))

def start_scheduler():
    sched = BackgroundScheduler(timezone=IST)
    sched.add_job(run_check, "cron", hour=HOUR, minute=MIN)
    sched.start()
    print(f"Scheduler started: daily at {HOUR:02d}:{MIN:02d} IST")
