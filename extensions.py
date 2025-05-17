import eventlet
eventlet.monkey_patch()

from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_socketio import SocketIO


db = SQLAlchemy()
bcrypt = Bcrypt() 

# Flask App Factory
socketio = SocketIO(cors_allowed_origins="*", async_mode='eventlet')  # Initialize outside