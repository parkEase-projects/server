from flask import Flask
from flask_cors import CORS
from config import Config
from dotenv import load_dotenv
import os

from extensions import db, bcrypt

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app)
    db.init_app(app)
    bcrypt.init_app(app)

    from routes.auth import auth_bp
    from routes.parking import parking_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True) 