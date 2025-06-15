from extensions import db, bcrypt, socketio
from flask import Flask
from flask_cors import CORS
from config import Config
from dotenv import load_dotenv
from threading import Thread
from utils.email_sender import init_mail
from models import User
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def create_default_admin():
    """Create default admin user if it doesn't exist"""
    try:
        # Check if admin exists
        admin = User.query.filter_by(username='admin').first()
        if admin:
            logger.info("Admin user already exists")
            return admin

        # Create new admin user
        logger.info("Creating default admin user...")
        admin = User(
            username='admin',
            email='admin@parkease.com',
            phone_number='1234567890',  # Default phone number
            role='admin'
        )
        admin.set_password('Admin@123')
        
        # Add to database
        db.session.add(admin)
        db.session.commit()
        
        # Verify the admin was created successfully
        created_admin = User.query.filter_by(username='admin').first()
        if created_admin and created_admin.check_password('Admin@123'):
            logger.info("Default admin user created successfully!")
            logger.info(f"Admin ID: {created_admin.id}")
            return created_admin
        else:
            logger.error("Failed to verify admin user creation")
            return None
            
    except Exception as e:
        logger.error(f"Error creating default admin user: {str(e)}")
        db.session.rollback()
        return None

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True, allow_headers=["Content-Type", "Authorization", "Access-Control-Allow-Credentials", "Access-Control-Allow-Origin", "Access-Control-Allow-Headers", "Access-Control-Allow-Methods"], methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])
    db.init_app(app)
    bcrypt.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*") 
    init_mail(app)  # Initialize Flask-Mail

    # Create default admin user
    with app.app_context():
        admin = create_default_admin()
        if admin:
            logger.info("Application initialized with admin user")
        else:
            logger.warning("Application initialized without admin user")

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.parking import parking_bp
    from routes.user import user_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')
    app.register_blueprint(user_bp, url_prefix='/api')

    return app

app = create_app()

# Start background thread after app is created
# thread = Thread(target=background_parking_loop, kwargs={'id': 1})
# thread.daemon = True
# thread.start()

# Entry Point
if __name__ == '__main__':
    socketio.run(app, debug=True, host="0.0.0.0", port=5000) 
