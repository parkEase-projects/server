from extensions import db, bcrypt, socketio
from flask import Flask
from flask_cors import CORS
from config import Config
from dotenv import load_dotenv
from threading import Thread
from utils.email_sender import init_mail


load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    CORS(app)
    db.init_app(app)
    bcrypt.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*") 
    init_mail(app)  # Initialize Flask-Mail

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.parking import parking_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')

    return app

app = create_app()

# Start background thread after app is created
# thread = Thread(target=background_parking_loop, kwargs={'id': 1})
# thread.daemon = True
# thread.start()

# Entry Point
if __name__ == '__main__':
    socketio.run(app, debug=True, host="0.0.0.0", port=5000) 
