import os
from pathlib import Path
 
# Get the directory containing config.py
basedir = Path(__file__).parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY','your_super_secret_key')
    # MySQL configuration
    DB_USER = os.environ.get('MYSQL_USER')
    DB_PASSWORD = os.environ.get('MYSQL_PASSWORD')
    DB_HOST = os.environ.get('DB_HOST','127.0.0.1')
    DB_NAME = os.environ.get('DB_NAME','park_ease')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-default-secret')

    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False