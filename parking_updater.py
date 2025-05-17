import base64
import cv2
import cv2
import pickle
from flask import current_app
import numpy as np
import time
from extensions import socketio
from flask_sqlalchemy import SQLAlchemy
from extensions import db

# width, height = 107, 48

from models import ParkingMap  # adjust import as needed

data = [{
            "mapId": 1,
            "vdo": "./assets/carPark.mp4",
            "posFile": "./assets/CarParkPos3"  # assuming this is a path or JSON string
        },]

def fetch_parking_map_data():
    maps = ParkingMap.query.all()
    data = []
    for m in maps:
        data.append({
            "mapId": m.id,
            "vdo": m.video_file,
            "posFile": m.positions_json  # assuming this is a path or JSON string
        })
    return data

def initialize_parking_data():

    with current_app.app_context():
        global data
        print("Dataaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",data)
        data = fetch_parking_map_data()

def check_parking(img_pro, posList):
    free_slots = []
    for pos in posList:
        x, y, park_index, width, height = pos
        img_crop = img_pro[y:y+height, x:x+width]
        count = cv2.countNonZero(img_crop)

        if count < 900:
            free_slots.append(park_index)
    return free_slots

def background_parking_loop(id = 1):    
    global data  # 👈 This is needed!

    currData = next((item for item in data if item["mapId"] == id), None)
    if currData is None:
        print(f"No data found for id {id}")
        return
    print(currData["posFile"])
    cap = cv2.VideoCapture(currData["vdo"])

    try:
        with open(currData["posFile"], "rb") as f:
            posList = pickle.load(f)
    except FileNotFoundError:
        posList = []

    while True:
        if cap.get(cv2.CAP_PROP_POS_FRAMES) == cap.get(cv2.CAP_PROP_FRAME_COUNT):
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        success, img = cap.read()
        if not success:
            continue

        img_original = img.copy()

        # Processing
        img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        img_blur = cv2.GaussianBlur(img_gray, (3, 3), 1)
        img_thresh = cv2.adaptiveThreshold(img_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY_INV, 25, 16)
        img_median = cv2.medianBlur(img_thresh, 5)
        kernel = np.ones((3, 3), np.uint8)
        img_dilate = cv2.dilate(img_median, kernel, iterations=1)

        free_slots = check_parking(img_dilate, posList)

        # Draw free slots on the frame (optional)
        for pos in posList:
            x, y, park_index, width, height = pos
            color = (0, 255, 0) if park_index in free_slots else (0, 0, 255)
            cv2.rectangle(img, (x, y), (x + width, y + height), color, 2)
            cv2.putText(
                img,
                str(park_index),
                (x + 5, y + 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        # Encode the image frame as JPEG
        _, buffer = cv2.imencode('.jpg', img)
        frame_encoded = base64.b64encode(buffer).decode('utf-8')
        _, buffer2 = cv2.imencode('.jpg', img_original)
        frame_original_encoded = base64.b64encode(buffer2).decode('utf-8')

        # Emit both frame and slot data
        socketio.emit('update_slots', {
            'free_slots': free_slots,
            'frame': frame_encoded,
            'frame_original': frame_original_encoded,
        })
        # socketio.emit('update_slots', {
        # 'free_slots': free_slots,
        # 'frame': frame_encoded,
        # 'map_id': id
        # }, room=f"map_{id}")

        time.sleep(0.01)