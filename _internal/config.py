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
    # LOCAL SQLITE DATABASE
    # ==========================================

    SQLALCHEMY_DATABASE_URI = (
        "sqlite:///"
        + os.path.join(BASE_DIR, "database.db")
    )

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