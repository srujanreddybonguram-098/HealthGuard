import os
import secrets
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load environment variables from .env file
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

class Config:
    """Base application configuration."""
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # Expose BASE_DIR on Config for migration and script path resolution
    BASE_DIR = BASE_DIR

    # Database resolution: Supports SQLite zero-config or MySQL
    DB_TYPE = os.environ.get("DATABASE_TYPE", "sqlite").lower()

    if os.environ.get("DATABASE_URL"):
        SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    elif DB_TYPE == "mysql":
        db_user = quote_plus(os.environ.get("DB_USER", "root"))
        db_password = quote_plus(os.environ.get("DB_PASSWORD", ""))
        db_host = os.environ.get("DB_HOST", "localhost")
        db_port = os.environ.get("DB_PORT", "3306")
        db_name = os.environ.get("DB_NAME", "healthguard_db")
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
        )
    else:
        # Default zero-config SQLite database stored inside database/
        sqlite_dir = BASE_DIR / "database"
        sqlite_dir.mkdir(parents=True, exist_ok=True)
        sqlite_path = sqlite_dir / "healthguard.db"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{sqlite_path.as_posix()}"

    # Indian Emergency Contacts Configuration
    EMERGENCY_NUMBERS = {
        "national_emergency": {"name": "National Emergency Number", "number": "112", "desc": "All-in-one emergency response"},
        "ambulance": {"name": "Medical Ambulance Response", "number": "108", "desc": "Toll-free emergency medical services"},
        "maternal_ambulance": {"name": "Janani Shishu Suraksha Karyakram (JSSK)", "number": "102", "desc": "Free transport for pregnant mothers & sick newborns"},
        "women_helpline": {"name": "Women in Distress Helpline", "number": "181", "desc": "24/7 support for women"},
        "childline": {"name": "Childline India", "number": "1098", "desc": "Emergency assistance for children in need"},
        "health_advice": {"name": "National Health Helpline", "number": "104", "desc": "Medical advice & health directory"},
        "tele_manas": {"name": "Tele-MANAS Mental Health", "number": "14416", "desc": "Free psychological counselling"},
    }

    # Reference Review Dates and Authority
    IMMUNIZATION_AUTHORITY = "Universal Immunization Programme (UIP), Ministry of Health & Family Welfare (MoHFW), Govt of India"
    SCHEDULE_REVIEW_DATE = "2024-2025"

class TestConfig(Config):
    """Configuration for automated test suite."""
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
