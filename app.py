import eventlet
eventlet.monkey_patch()
from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO
from config import Config
from dotenv import load_dotenv
from threading import Thread
import cv2
import pickle
import numpy as np
import cvzone
import os
import time


from extensions import db, bcrypt

load_dotenv()

# Flask App Factory
socketio = SocketIO(cors_allowed_origins="*", async_mode='eventlet')  # Initialize outside

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    CORS(app)
    db.init_app(app)
    bcrypt.init_app(app)
    # socketio.init_app(app)  # Initialize SocketIO with app
    socketio.init_app(app, cors_allowed_origins="*")  # <--- Attach it to app


    # Register Blueprints
    from routes.auth import auth_bp
    from routes.parking import parking_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')

    return app

app = create_app()

# --- Background Task Logic (OpenCV Processing + WebSocket Broadcast) ---

cap = cv2.VideoCapture("./assets/carPark.mp4")


try:
    with open("./assets/CarParkPos", "rb") as f:
        posList = pickle.load(f)
except FileNotFoundError:
    posList = []

width, height = 107, 48

def check_parking(img_pro):
    free_slots = []
    for pos in posList:
        x, y, park_index = pos
        img_crop = img_pro[y:y+height, x:x+width]
        count = cv2.countNonZero(img_crop)

        if count < 900:
            free_slots.append(park_index)
    return free_slots

def background_parking_loop():
    while True:
        if cap.get(cv2.CAP_PROP_POS_FRAMES) == cap.get(cv2.CAP_PROP_FRAME_COUNT):
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        success, img = cap.read()
        if not success:
            continue

        img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        img_blur = cv2.GaussianBlur(img_gray, (3, 3), 1)
        img_thresh = cv2.adaptiveThreshold(img_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                           cv2.THRESH_BINARY_INV, 25, 16)
        img_median = cv2.medianBlur(img_thresh, 5)
        kernel = np.ones((3, 3), np.uint8)
        img_dilate = cv2.dilate(img_median, kernel, iterations=1)

        free_slots = check_parking(img_dilate)

        # Emit to all connected WebSocket clients
        socketio.emit('update_slots', {'free_slots': free_slots})
        print(free_slots)

        time.sleep(1)  # Adjust for frequency

# Start background thread after app is created
thread = Thread(target=background_parking_loop)
thread.daemon = True
thread.start()

# Entry Point
if __name__ == '__main__':
    socketio.run(app, debug=True, host="0.0.0.0", port=5000)  # <--- use `socketio.run`
