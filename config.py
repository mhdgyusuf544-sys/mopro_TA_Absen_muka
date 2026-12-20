import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-this-key")
    DATABASE_CONFIG = {
        "host": os.getenv("DATABASE_HOST", "127.0.0.1"),
        "port": int(os.getenv("DATABASE_PORT", "3306")),
        "database": os.getenv("DATABASE_NAME", "face_attendance"),
        "user": os.getenv("DATABASE_USER", "root"),
        "password": os.getenv("DATABASE_PASSWORD", ""),
    }
    FACE_MODEL_DIR = Path(os.getenv("FACE_MODEL_DIR", BASE_DIR / "private_models"))
    FACE_MATCH_THRESHOLD = float(os.getenv("FACE_MATCH_THRESHOLD", "1.128"))
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "ChangeMe-Immediately-123!")
    ATTENDANCE_START_TIME = os.getenv("ATTENDANCE_START_TIME", "08:00")
    ATTENDANCE_LATE_TIME = os.getenv("ATTENDANCE_LATE_TIME", "08:15")
    TIMEZONE = os.getenv("TIMEZONE", "Asia/Jakarta")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
