from app import app
from extensions import db
from models import User
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def ensure_admin_exists():
    with app.app_context():
        try:
            # Check if admin exists
            admin = User.query.filter_by(username='admin').first()
            
            if not admin:
                logger.info("Admin user not found. Creating admin user...")
                # Create admin user
                admin = User(
                    username='admin',
                    email='rakshiya2001@gmail.com',
                    phone_number='1234567890',
                    role='admin'
                )
                admin.set_password('Admin@1234')
                db.session.add(admin)
                db.session.commit()
                logger.info("Admin user created successfully!")
            else:
                # Update admin if exists
                logger.info("Admin user exists. Updating credentials...")
                admin.email = 'rakshiya2001@gmail.com'
                admin.role = 'admin'
                admin.set_password('Admin@1234')
                db.session.commit()
                logger.info("Admin user updated successfully!")

            # Verify admin exists
            admin = User.query.filter_by(username='admin').first()
            if admin:
                logger.info(f"Admin user verified: {admin.username} ({admin.email})")
            else:
                logger.error("Failed to verify admin user!")

        except Exception as e:
            logger.error(f"Error ensuring admin exists: {e}")
            db.session.rollback()
            raise
        finally:
            db.session.close()

if __name__ == '__main__':
    ensure_admin_exists() 