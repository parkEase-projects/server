from app import app
from extensions import db
from models import User, ParkingArea, ParkingSlot, BookedSlot, BookingHistory

with app.app_context():
    # Create all database tables
    db.create_all()
    print("Database tables created successfully!") 