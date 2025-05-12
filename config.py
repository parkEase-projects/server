import os
from pathlib import Path

# Get the directory containing config.py
basedir = Path(__file__).parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your_secret_key')
    # Use SQLite database
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{basedir}/park_ease.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False 