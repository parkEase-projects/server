from app import app
from extensions import db, bcrypt
from models import User, ParkingArea, ParkingSlot, BookedSlot, BookingHistory
from datetime import datetime, timedelta
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def insert_dummy_data():
    with app.app_context():
        try:
            # Clear existing data
            logger.debug("Clearing existing data...")
            BookedSlot.query.delete()
            BookingHistory.query.delete()
            ParkingSlot.query.delete()
            ParkingArea.query.delete()
            User.query.delete()
            db.session.commit()
            logger.debug("Successfully cleared existing data")

            # Create admin user
            logger.debug("Creating admin user...")
            admin = User(
                username='admin',
                email='admin@parkease.com',
                phone_number='1234567890',
                role='admin'
            )
            admin.set_password('admin123')

            # Create regular user
            logger.debug("Creating regular user...")
            user = User(
                username='john_doe',
                email='john@example.com',
                phone_number='9876543210',
                role='parker'
            )
            user.set_password('user123')

            db.session.add_all([admin, user])
            db.session.commit()
            logger.debug("Successfully created users")

            # Create parking areas
            logger.debug("Creating parking areas...")
            areas = [
                ParkingArea(
                    name='Block A Parking',
                    total_slots=30,
                    description='Near Block A with covered parking',
                    status='active'
                ),
                ParkingArea(
                    name='Visitor Parking',
                    total_slots=20,
                    description='Designated visitor parking area with CCTV surveillance',
                    status='active'
                )
            ]
            db.session.add_all(areas)
            db.session.commit()
            logger.debug(f"Successfully created {len(areas)} parking areas")

            # Create parking slots for each area
            logger.debug("Creating parking slots...")
            for area in areas:
                slots = []
                for i in range(1, area.total_slots + 1):
                    slot = ParkingSlot(
                        slot_number=i,
                        area_id=area.id,
                        status='available'
                    )
                    slots.append(slot)
                db.session.add_all(slots)
            db.session.commit()
            logger.debug("Successfully created parking slots")

            # Create some sample bookings
            logger.debug("Creating sample bookings...")
            current_time = datetime.utcnow()
            
            # Active booking
            slot1 = ParkingSlot.query.filter_by(area_id=areas[0].id, slot_number=1).first()
            if slot1:
                active_booking = BookedSlot(
                    user_id=user.id,
                    slot_id=slot1.id,
                    start_time=current_time,
                    end_time=current_time + timedelta(hours=2),
                    amount=100
                )
                db.session.add(active_booking)
                slot1.status = 'occupied'
            
            # Past booking
            slot2 = ParkingSlot.query.filter_by(area_id=areas[1].id, slot_number=1).first()
            if slot2:
                past_booking = BookingHistory(
                    user_id=user.id,
                    slot_id=slot2.id,
                    area_id=areas[1].id,
                    start_time=current_time - timedelta(days=1),
                    end_time=current_time - timedelta(days=1) + timedelta(hours=3),
                    amount=150,
                    booking_status='completed'
                )
                db.session.add(past_booking)
            
            # Future booking
            slot3 = ParkingSlot.query.filter_by(area_id=areas[0].id, slot_number=1).first()
            if slot3:
                future_booking = BookedSlot(
                    user_id=user.id,
                    slot_id=slot3.id,
                    start_time=current_time + timedelta(days=1),
                    end_time=current_time + timedelta(days=1) + timedelta(hours=4),
                    amount=200
                )
                db.session.add(future_booking)
                slot3.status = 'booked'
            
            db.session.commit()
            logger.debug("Successfully created sample bookings")

            # Verify the data
            logger.debug("\nVerifying database state:")
            users = User.query.all()
            logger.debug(f"Users in database: {len(users)}")
            for user in users:
                logger.debug(f"User: {user.username} - Role: {user.role}")

            areas = ParkingArea.query.all()
            logger.debug(f"Parking Areas in database: {len(areas)}")
            for area in areas:
                logger.debug(f"Area: {area.name} - Total slots: {area.total_slots}")
                slots = ParkingSlot.query.filter_by(area_id=area.id).all()
                logger.debug(f"Slots in area {area.name}: {len(slots)}")

            bookings = BookedSlot.query.all()
            logger.debug(f"Active/Future Bookings: {len(bookings)}")
            history = BookingHistory.query.all()
            logger.debug(f"Past Bookings: {len(history)}")

            logger.debug("Database setup completed successfully")

        except Exception as e:
            logger.error(f"Error during database setup: {e}")
            db.session.rollback()
            raise
        finally:
            db.session.close()

if __name__ == '__main__':
    insert_dummy_data() 