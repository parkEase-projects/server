import os
from pathlib import Path
from datetime import timedelta
from flask_cors import CORS

# Get the directory containing config.py
basedir = Path(__file__).parent

class Config:
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your_super_secret_key')
    
    # Database settings
    SQLALCHEMY_DATABASE_URI = os.environ.get('SQLALCHEMY_DATABASE_URI', 'sqlite:///parkease.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT settings
    JWT_SECRET_KEY = os.environ.get('SECRET_KEY', 'your_secret_key_here')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    
    # Email settings
    MAIL_SERVER = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('EMAIL_USER', 'akshiravi2604@gmail.com')
    MAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', 'qslr pycy ffxa txbe')
    MAIL_DEFAULT_SENDER = os.environ.get('EMAIL_USER', 'akshiravi2604@gmail.com')
    
    # Other settings
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

    # MySQL configuration
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD','praveen123')
    DB_HOST = os.environ.get('DB_HOST','127.0.0.1')
    DB_NAME = os.environ.get('DB_NAME','park_ease')
    
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False