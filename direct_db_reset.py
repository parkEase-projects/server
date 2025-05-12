import sqlite3
import os
import logging

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def reset_database():
    db_path = 'park_ease.db'
    
    # Delete the database file if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
        logger.debug(f"Deleted existing database file: {db_path}")
    
    # Create a new database connection
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Create tables
        cursor.execute('''
        CREATE TABLE parking_area (
            id INTEGER PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE,
            total_slots INTEGER NOT NULL,
            description VARCHAR(200),
            status VARCHAR(20) DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE parking_slot (
            id INTEGER PRIMARY KEY,
            slot_number INTEGER NOT NULL,
            area_id INTEGER NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'available',
            FOREIGN KEY (area_id) REFERENCES parking_area (id),
            UNIQUE (slot_number, area_id)
        )
        ''')
        
        # Insert parking areas
        areas = [
            (1, 'Main Entrance', 10, 'Near the main building entrance', 'active'),
            (2, 'Side Parking', 10, 'Next to the side entrance', 'active')
        ]
        cursor.executemany('INSERT INTO parking_area (id, name, total_slots, description, status) VALUES (?, ?, ?, ?, ?)', areas)
        logger.debug("Inserted parking areas")
        
        # Insert parking slots
        slots = []
        for area_id in [1, 2]:
            for slot_num in range(1, 11):
                slots.append((slot_num, area_id, 'available'))
        
        cursor.executemany('INSERT INTO parking_slot (slot_number, area_id, status) VALUES (?, ?, ?)', slots)
        logger.debug("Inserted parking slots")
        
        # Commit the changes
        conn.commit()
        
        # Verify the data
        logger.debug("\nVerifying database contents:")
        
        cursor.execute('SELECT * FROM parking_area')
        areas = cursor.fetchall()
        logger.debug(f"Parking Areas ({len(areas)}):")
        for area in areas:
            logger.debug(f"Area ID: {area[0]}, Name: {area[1]}, Total Slots: {area[2]}")
        
        cursor.execute('SELECT * FROM parking_slot')
        slots = cursor.fetchall()
        logger.debug(f"\nParking Slots ({len(slots)}):")
        for slot in slots:
            logger.debug(f"Slot ID: {slot[0]}, Number: {slot[1]}, Area: {slot[2]}, Status: {slot[3]}")
        
        logger.debug("\nDatabase reset completed successfully")
        
    except Exception as e:
        logger.error(f"Error during database reset: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    reset_database() 