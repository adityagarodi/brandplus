import os
from pathlib import Path
from dotenv import load_dotenv

# Base Directory: root of the brandpulse project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file if present
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application Configuration Settings"""

    # Secret key for session management and CSRF protection
    SECRET_KEY = os.getenv("APP_SECRET_KEY") or os.getenv("SECRET_KEY", "brandpulse-dev-secret-key-2026")

    # Debug mode flag
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")

    # Directory Paths
    DATA_DIR = BASE_DIR / "data"
    DATABASE_DIR = BASE_DIR / "database"

    # SQLite Database file path
    DATABASE_PATH = DATABASE_DIR / "brandpulse.db"

    # Sample Data CSV path
    SAMPLE_DATA_PATH = DATA_DIR / "sample_data.csv"

    # Twitter / X API Credentials
    TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "").strip()
    TWITTER_API_KEY = os.getenv("TWITTER_API_KEY", "").strip()
    TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET", "").strip()
    TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN", "").strip()
    TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "").strip()

    # Default Data Source ('sample' or 'twitter')
    DEFAULT_DATA_SOURCE = os.getenv("DEFAULT_DATA_SOURCE", "sample").strip()

    # VADER Sentiment Thresholds
    # In standard VADER:
    # compound >= 0.05  => Positive
    # compound <= -0.05 => Negative
    # between -0.05 and 0.05 => Neutral
    VADER_POS_THRESHOLD = 0.05
    VADER_NEG_THRESHOLD = -0.05

    @classmethod
    def is_twitter_configured(cls) -> bool:
        """Returns True if at least the Twitter Bearer Token is provided."""
        return bool(cls.TWITTER_BEARER_TOKEN)

