# alerts.py (Ensure this is the complete content of your file)
import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

# SMTP config
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

def send_email(to_email: str, subject: str, body: str) -> bool:
    """Sends an email alert using configured SMTP settings."""
    if not (SMTP_HOST and SMTP_USER and SMTP_PASSWORD):
        print("Email sending skipped: SMTP credentials not fully configured.")
        return False
    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = SMTP_USER
        msg["To"] = to_email
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_USER, [to_email], msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print("Email send error:", e)
        return False

# Twilio SMS (optional)
TW_SID = os.getenv("TWILIO_ACCOUNT_SID")
TW_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TW_FROM = os.getenv("TWILIO_FROM_NUMBER")

# Check if Twilio is installable/available (this uses the try/except block you provided)
try:
    from twilio.rest import Client as TwilioClient
    TW_AVAILABLE = True
except ImportError:
    TW_AVAILABLE = False
except Exception:
    TW_AVAILABLE = False


def send_sms(to_number: str, body: str) -> bool:
    """Sends an SMS alert using Twilio API credentials."""
    if not (TW_SID and TW_TOKEN and TW_FROM and TW_AVAILABLE):
        print("SMS sending skipped: Twilio is not configured or Twilio library is missing.")
        return False
    try:
        client = TwilioClient(TW_SID, TW_TOKEN)
        # Note: Twilio requires the 'to' number to be E.164 format (e.g., +15551234567)
        client.messages.create(body=body, from_=TW_FROM, to=to_number)
        return True
    except Exception as e:
        print("SMS send error:", e)
        return False