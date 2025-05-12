from app import create_app
from extensions import db
from models import ParkingArea, ParkingSlot
import logging
import sqlite3
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def reset_slots():
    app = create_app()
    
    # Get the database path
    db_path = Path(app.root_path) / 'park_ease.db'
    logger.debug(f"Database path: {db_path}")
    
    with app.app_context():
        # Close any existing connections
        db.session.remove()
        db.engine.dispose()
        
        logger.debug("Starting database reset...")
        
        try:
            # Delete all existing bookings first (if any)
            from models import BookedSlot
            count = BookedSlot.query.count()
            logger.debug(f"Found {count} existing bookings")
            BookedSlot.query.delete()
            logger.debug("Deleted all existing bookings")
        except Exception as e:
            logger.error(f"Error deleting bookings: {e}")
            pass

        # Delete all existing slots and areas
        logger.debug("Deleting existing slots and areas...")
        try:
            slot_count = ParkingSlot.query.count()
            area_count = ParkingArea.query.count()
            logger.debug(f"Found {slot_count} slots and {area_count} areas")
            
            ParkingSlot.query.delete()
            ParkingArea.query.delete()
            db.session.commit()
            logger.debug("Successfully deleted existing slots and areas")
        except Exception as e:
            logger.error(f"Error deleting slots and areas: {e}")
            db.session.rollback()
            raise
        
        # Create new parking area
        logger.debug("Creating new parking area...")
        try:
            area = ParkingArea(
                id=1,  # Force ID to be 1
                name='Main Entrance',
                total_slots=20,
                description='Main parking area'
            )
            db.session.add(area)
            db.session.commit()
            logger.debug(f"Created parking area with ID: {area.id}")
        except Exception as e:
            logger.error(f"Error creating parking area: {e}")
            db.session.rollback()
            raise
        
        # Create 20 available slots
        logger.debug("Creating new parking slots...")
        try:
            for i in range(1, 21):
                slot = ParkingSlot(
                    slot_number=i,
                    area_id=area.id,
                    status='available'
                )
                db.session.add(slot)
                logger.debug(f"Added slot {i} to session")
            
            db.session.commit()
            logger.debug("Successfully committed all new slots")
        except Exception as e:
            logger.error(f"Error creating slots: {e}")
            db.session.rollback()
            raise
        
        # Verify the database state
        logger.debug("\nVerifying database state after reset:")
        areas = ParkingArea.query.all()
        logger.debug(f"Parking Areas in database: {len(areas)}")
        for area in areas:
            logger.debug(f"Area: {area.id} - {area.name} - Total slots: {area.total_slots}")
        
        slots = ParkingSlot.query.all()
        logger.debug(f"Parking Slots in database: {len(slots)}")
        for slot in slots:
            logger.debug(f"Slot: {slot.id} - Number: {slot.slot_number} - Status: {slot.status}")
        
        # Verify using direct SQLite connection
        logger.debug("\nVerifying using direct SQLite connection:")
        try:
            with sqlite3.connect(str(db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM parking_area")
                area_count = cursor.fetchone()[0]
                cursor.execute("SELECT COUNT(*) FROM parking_slot")
                slot_count = cursor.fetchone()[0]
                logger.debug(f"Direct SQLite check - Areas: {area_count}, Slots: {slot_count}")
        except Exception as e:
            logger.error(f"Error checking database directly: {e}")
        
        logger.debug("Database reset completed successfully")
        
        # Final cleanup
        db.session.remove()
        db.engine.dispose()

if __name__ == '__main__':
    reset_slots() 