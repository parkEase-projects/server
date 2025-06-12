from app import app
from extensions import db
from models import User, ParkingArea, ParkingSlot, BookedSlot, BookingHistory
from sqlalchemy import create_engine
from sqlalchemy_utils import database_exists, create_database
from config import Config

def setup_database():
    # Create database if it doesn't exist
    engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
    if not database_exists(engine.url):
        create_database(engine.url)
        print(f"Created database: {Config.SQLALCHEMY_DATABASE_URI}")

    # Create all tables
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")

if __name__ == "__main__":
    setup_database() 