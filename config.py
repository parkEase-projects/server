import os
from pathlib import Path

# Get the directory containing config.py
basedir = Path(__file__).parent

class Config:
    # SECURITY WARNING: keep the secret key used in production secret!
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError("No SECRET_KEY set in environment variables!")

    # Database configuration
    # These values should be set in your .env file
    DB_USER = os.environ.get('MYSQL_USER')
    DB_PASSWORD = os.environ.get('MYSQL_PASSWORD')
    DB_HOST = os.environ.get('MYSQL_HOST')
    DB_NAME = os.environ.get('MYSQL_DB')

    # Validate required environment variables
    if not DB_USER or not DB_PASSWORD:
        raise ValueError("Database credentials not set in environment variables! Check your .env file.")

    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False 