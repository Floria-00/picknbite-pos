import os
import sys


class Config:

    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "picknbite_offline_secret_key"
    )

    # ==========================================
    # APPLICATION DIRECTORY
    # ==========================================

    if getattr(sys, "frozen", False):
        BASE_DIR = os.path.dirname(sys.executable)
    else:
        BASE_DIR = os.path.abspath(
            os.path.dirname(__file__)
        )

    # ==========================================
    # DATABASE (SQLite locally, DATABASE_URL online)
    # ==========================================

    DB_PATH = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "database.db")
    _db_url = os.environ.get("DATABASE_URL", "").strip()
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)

    SQLALCHEMY_DATABASE_URI = _db_url or ("sqlite:///" + DB_PATH)

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ==========================================
    # UPLOAD FOLDER
    # ==========================================

    UPLOAD_FOLDER = os.path.join(
        BASE_DIR,
        "static",
        "uploads"
    )

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
