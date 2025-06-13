from app import app
from extensions import db, bcrypt
from models import User, ParkingArea, ParkingSlot, BookedSlot, BookingHistory, SecurityCamera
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
            SecurityCamera.query.delete()
            User.query.delete()
            db.session.commit()
            logger.debug("Successfully cleared existing data")

            # Create admin user with hardcoded credentials
            logger.debug("Creating admin user...")
            admin = User(
                username='admin',
                email='rakshiya2001@gmail.com',
                phone_number='1234567890',
                role='admin'
            )
            admin.set_password('Admin@1234')

            # Create security users
            logger.debug("Creating security users...")
            security1 = User(
                username='security1',
                email='security1@parkease.com',
                phone_number='9876543210',
                role='security'
            )
            security1.set_password('Security@123')

            security2 = User(
                username='security2',
                email='security2@parkease.com',
                phone_number='9876543211',
                role='security'
            )
            security2.set_password('Security@123')

            # Create regular parker
            logger.debug("Creating regular parker...")
            parker = User(
                username='john_doe',
                email='john@example.com',
                phone_number='9876543212',
                role='parker'
            )
            parker.set_password('user123')

            db.session.add_all([admin, security1, security2, parker])
            db.session.commit()
            logger.debug("Successfully created users")

            # Create parking areas
            logger.debug("Creating parking areas...")
            areas = [
                ParkingArea(name='Ground Floor', total_slots=10, description='Ground floor parking near main entrance'),
                ParkingArea(name='VIP Section', total_slots=5, description='Reserved parking for VIP vehicles'),
                ParkingArea(name='Basement Level', total_slots=15, description='Underground parking area')
            ]
            db.session.add_all(areas)
            db.session.commit()
            logger.debug(f"Successfully created {len(areas)} parking areas")

            # Create security cameras
            logger.debug("Creating security cameras...")
            cameras = [
                SecurityCamera(
                    name='Ground Floor Entrance',
                    location='Main Entrance',
                    camera_url='rtsp://camera1.stream',
                    area_id=areas[0].id
                ),
                SecurityCamera(
                    name='VIP Area Camera',
                    location='VIP Section',
                    camera_url='rtsp://camera2.stream',
                    area_id=areas[1].id
                ),
                SecurityCamera(
                    name='Basement Camera 1',
                    location='Basement Entry',
                    camera_url='rtsp://camera3.stream',
                    area_id=areas[2].id
                ),
                SecurityCamera(
                    name='Basement Camera 2',
                    location='Basement Exit',
                    camera_url='rtsp://camera4.stream',
                    area_id=areas[2].id
                )
            ]
            db.session.add_all(cameras)
            db.session.commit()
            logger.debug(f"Successfully created {len(cameras)} security cameras")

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
                    user_id=parker.id,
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
                    user_id=parker.id,
                    slot_id=slot2.id,
                    start_time=current_time - timedelta(days=1),
                    end_time=current_time - timedelta(days=1) + timedelta(hours=3),
                    amount=150,
                    status='completed'
                )
                db.session.add(past_booking)
            
            # Future booking
            slot3 = ParkingSlot.query.filter_by(area_id=areas[2].id, slot_number=1).first()
            if slot3:
                future_booking = BookedSlot(
                    user_id=parker.id,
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

            cameras = SecurityCamera.query.all()
            logger.debug(f"Security Cameras: {len(cameras)}")
            for camera in cameras:
                logger.debug(f"Camera: {camera.name} - Location: {camera.location}")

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