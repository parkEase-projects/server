import eventlet
eventlet.monkey_patch()

from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from dotenv import load_dotenv
import os

from extensions import db, bcrypt, socketio
from threading import Thread
from routes.auth import auth_bp
from routes.parking import parking_bp
from routes.booking import booking_bp
from routes.reports import reports_bp
from routes.user import user_bp


load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    CORS(app)
    db.init_app(app)
    bcrypt.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*") 


    # Register Blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')
    app.register_blueprint(booking_bp, url_prefix='/api/booking')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(user_bp, url_prefix='/api/user')

    # Serve uploaded files
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(os.path.join(app.root_path, 'uploads'), filename)

    return app

app = create_app()

# Start background thread after app is created
# thread = Thread(target=background_parking_loop, kwargs={'id': 1})
# thread.daemon = True
# thread.start()

# Entry Point
if __name__ == '__main__':
    socketio.run(app, debug=True, host="0.0.0.0", port=5000) 
