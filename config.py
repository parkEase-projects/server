import os
from pathlib import Path

# Get the directory containing config.py
basedir = Path(__file__).parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your_secret_key')
    # MySQL configuration
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'NewStrongPassword123!')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_NAME = os.environ.get('DB_NAME', 'park_ease')
    
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False 