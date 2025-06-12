from app import app
from extensions import db
from models import User, ParkingArea, ParkingSlot, BookedSlot, BookingHistory
from sqlalchemy import create_engine, text
from config import Config

def reset_database():
    # Drop and recreate database
    engine = create_engine(f'mysql+pymysql://{Config.DB_USER}:{Config.DB_PASSWORD}@{Config.DB_HOST}/')
    
    with engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {Config.DB_NAME}"))
        conn.execute(text(f"CREATE DATABASE {Config.DB_NAME}"))
        conn.commit()
        print(f"Database '{Config.DB_NAME}' has been reset.")

    # Create all tables
    with app.app_context():
        db.create_all()
        print("All tables have been recreated successfully!")

if __name__ == "__main__":
    reset_database() 