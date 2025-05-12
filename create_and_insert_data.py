from app import create_app
from extensions import db
from models import ParkingArea, ParkingSlot, BookedSlot
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def create_and_insert_data():
    app = create_app()
    with app.app_context():
        logger.debug("Starting database setup...")
        
        # Make sure all tables are created
        db.create_all()
        logger.debug("Created all tables")
        
        try:
            # First clear existing data
            BookedSlot.query.delete()
            ParkingSlot.query.delete()
            ParkingArea.query.delete()
            db.session.commit()
            logger.debug("Cleared existing data")
            
            # Create parking areas
            areas_data = [
                {
                    'id': 1,
                    'name': 'Main Entrance',
                    'total_slots': 10,
                    'description': 'Near the main building entrance'
                },
                {
                    'id': 2,
                    'name': 'Side Parking',
                    'total_slots': 10,
                    'description': 'Next to the side entrance'
                }
            ]
            
            areas = []
            for area_data in areas_data:
                area = ParkingArea(**area_data)
                db.session.add(area)
                areas.append(area)
            db.session.commit()
            logger.debug(f"Created {len(areas)} parking areas")
            
            # Create parking slots
            slots = []
            for area in areas:
                for i in range(1, area.total_slots + 1):
                    slot = ParkingSlot(
                        slot_number=i,
                        area_id=area.id,
                        status='available'
                    )
                    db.session.add(slot)
                    slots.append(slot)
            db.session.commit()
            logger.debug(f"Created {len(slots)} parking slots")
            
            # Verify the data
            logger.debug("\nVerifying database state:")
            areas = ParkingArea.query.all()
            logger.debug(f"Parking Areas in database: {len(areas)}")
            for area in areas:
                logger.debug(f"Area: {area.id} - {area.name} - Total slots: {area.total_slots}")
                area_slots = ParkingSlot.query.filter_by(area_id=area.id).all()
                logger.debug(f"Slots in area {area.name}: {len(area_slots)}")
                for slot in area_slots:
                    logger.debug(f"Slot: {slot.id} - Number: {slot.slot_number} - Status: {slot.status}")
            
            logger.debug("Database setup completed successfully")
            
        except Exception as e:
            logger.error(f"Error during database setup: {e}")
            db.session.rollback()
            raise
        finally:
            db.session.close()

if __name__ == '__main__':
    create_and_insert_data() 