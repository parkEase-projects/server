from app import create_app
from models import ParkingArea, ParkingSlot
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def verify_database():
    app = create_app()
    with app.app_context():
        logger.debug("Verifying database through Flask/SQLAlchemy:")
        
        # Check parking areas
        areas = ParkingArea.query.all()
        logger.debug(f"\nParking Areas ({len(areas)}):")
        for area in areas:
            logger.debug(f"Area ID: {area.id}, Name: {area.name}, Total Slots: {area.total_slots}")
            
            # Get slots for this area
            slots = ParkingSlot.query.filter_by(area_id=area.id).all()
            logger.debug(f"Slots in {area.name} ({len(slots)}):")
            for slot in slots:
                logger.debug(f"Slot ID: {slot.id}, Number: {slot.slot_number}, Status: {slot.status}")
            logger.debug("")

if __name__ == '__main__':
    verify_database() 