"""Configuration for 晋宜斋联络系统"""
import os
from pathlib import Path

# Project root: app/config.py -> app/ -> jinyizhai-backend/
BASE_DIR = Path(__file__).resolve().parent.parent

# Database
DB_PATH = BASE_DIR / "data" / "jinyizhai.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Uploads
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Backups
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# Server
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8899"))

# Admin
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "jinyizhai2026")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production-really")

# Zoho SMTP (email)
ZOHO_SMTP_HOST = os.getenv("ZOHO_SMTP_HOST", "smtp.zoho.com")
ZOHO_SMTP_PORT = int(os.getenv("ZOHO_SMTP_PORT", "587"))
ZOHO_SMTP_USER = os.getenv("ZOHO_SMTP_USER", "info@chineseartconservation.com")
ZOHO_SMTP_PASS = os.getenv("ZOHO_SMTP_PASS", "hvSifGdZy8nu")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "info@chineseartconservation.com")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "8517646562")
