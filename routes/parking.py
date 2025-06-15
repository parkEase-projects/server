import os
from flask import Blueprint, request, jsonify
from extensions import db
from models import ParkingArea, ParkingSlot, BookedSlot, BookingHistory, User
from datetime import datetime, timedelta

parking_bp = Blueprint('parking', __name__)

# Parking Area Routes
@parking_bp.route('/areas', methods=['GET'])
def get_parking_areas():
    areas = ParkingArea.query.all()
    return jsonify([{
        'id': area.id,
        'name': area.name,
        'total_slots': area.total_slots,
        'description': area.description,
        'status': area.status,
        'available_slots': len([s for s in area.slots if s.status == 'available'])
    } for area in areas]), 200

@parking_bp.route('/areas/<int:area_id>/slots', methods=['GET'])
def get_area_slots(area_id):
    area = ParkingArea.query.get_or_404(area_id)
    return jsonify([{
        'id': slot.id,
        'slot_number': slot.slot_number,
        'status': slot.status,
        'current_booking': {
            'start_time': slot.current_booking.start_time.isoformat(),
            'end_time': slot.current_booking.end_time.isoformat()
        } if slot.current_booking else None
    } for slot in area.slots]), 200

@parking_bp.route('/slots/available', methods=['GET'])
def get_available_slots():
    start_time = datetime.fromisoformat(request.args.get('start_time'))
    end_time = datetime.fromisoformat(request.args.get('end_time'))
    area_id = request.args.get('area_id', type=int)

    # Get all slots in the area
    query = ParkingSlot.query
    if area_id:
        query = query.filter_by(area_id=area_id)
    
    available_slots = []
    for slot in query.all():
        # Check if slot is available and not booked during the requested time
        if slot.status == 'available':
            conflicting_booking = BookedSlot.query.filter(
                BookedSlot.slot_id == slot.id,
                BookedSlot.booking_status == 'active',
                BookedSlot.start_time < end_time,
                BookedSlot.end_time > start_time
            ).first()
            
            if not conflicting_booking:
                available_slots.append({
                    'id': slot.id,
                    'slot_number': slot.slot_number,
                    'area_id': slot.area_id,
                    'area_name': slot.area.name
                })

    return jsonify(available_slots), 200

# Booking Routes
@parking_bp.route('/book', methods=['POST'])
def book_slot():
    data = request.json
    slot = ParkingSlot.query.get_or_404(data['slot_id'])
    
    # Validate slot availability
    if slot.status != 'available':
        return jsonify({'error': 'Slot is not available'}), 400
    
    # Check for conflicting bookings
    start_time = datetime.fromisoformat(data['start_time'])
    end_time = datetime.fromisoformat(data['end_time'])
    
    conflicting_booking = BookedSlot.query.filter(
        BookedSlot.slot_id == slot.id,
        BookedSlot.booking_status == 'active',
        BookedSlot.start_time < end_time,
        BookedSlot.end_time > start_time
    ).first()
    
    if conflicting_booking:
        return jsonify({'error': 'Slot is already booked for this time period'}), 400
    
    # Create booking
    booking = BookedSlot(
        user_id=data['user_id'],
        slot_id=slot.id,
        start_time=start_time,
        end_time=end_time,
        vehicle_number=data['vehicle_number'],
        amount=data['amount']
    )
    
    db.session.add(booking)
    db.session.commit()
    
    return jsonify({
        'message': 'Booking successful',
        'booking_id': booking.id
    }), 201

@parking_bp.route('/bookings/user/<int:user_id>', methods=['GET'])
def get_user_bookings(user_id):
    active_bookings = BookedSlot.query.filter_by(
        user_id=user_id,
        booking_status='active'
    ).all()
    
    return jsonify([{
        'id': booking.id,
        'slot_number': booking.slot.slot_number,
        'area_name': booking.slot.area.name,
        'start_time': booking.start_time.isoformat(),
        'end_time': booking.end_time.isoformat(),
        'vehicle_number': booking.vehicle_number,
        'amount': booking.amount,
        'status': booking.booking_status
    } for booking in active_bookings]), 200

@parking_bp.route('/bookings/history/<int:user_id>', methods=['GET'])
def get_booking_history(user_id):
    history = BookingHistory.query.filter_by(user_id=user_id).order_by(
        BookingHistory.created_at.desc()
    ).all()
    
    return jsonify([{
        'id': record.id,
        'area_name': ParkingArea.query.get(record.area_id).name,
        'slot_number': ParkingSlot.query.get(record.slot_id).slot_number,
        'start_time': record.start_time.isoformat(),
        'end_time': record.end_time.isoformat(),
        'actual_end_time': record.actual_end_time.isoformat() if record.actual_end_time else None,
        'vehicle_number': record.vehicle_number,
        'amount': record.amount,
        'status': record.booking_status,
        'remarks': record.remarks
    } for record in history]), 200

@parking_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
def cancel_booking(booking_id):
    booking = BookedSlot.query.get_or_404(booking_id)
    
    if booking.booking_status != 'active':
        return jsonify({'error': 'Booking is not active'}), 400
    
    # Move to history
    history = BookingHistory(
        user_id=booking.user_id,
        slot_id=booking.slot_id,
        area_id=booking.slot.area_id,
        start_time=booking.start_time,
        end_time=booking.end_time,
        booking_status='cancelled',
        vehicle_number=booking.vehicle_number,
        amount=booking.amount,
        remarks='Cancelled by user'
    )
    
    booking.booking_status = 'cancelled'
    db.session.add(history)
    db.session.commit()
    
    return jsonify({'message': 'Booking cancelled successfully'}), 200

# Admin Routes for Managing Parking Areas
@parking_bp.route('/areas', methods=['POST'])
def create_parking_area():
    data = request.json
    
    # Validate admin role
    user = User.query.get(data['user_id'])
    if user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    area = ParkingArea(
        name=data['name'],
        total_slots=data['total_slots'],
        description=data.get('description', '')
    )
    
    db.session.add(area)
    db.session.commit()
    
    # Create parking slots for this area
    for i in range(1, data['total_slots'] + 1):
        slot = ParkingSlot(
            slot_number=i,
            area_id=area.id
        )
        db.session.add(slot)
    
    db.session.commit()
    
    return jsonify({
        'message': 'Parking area created successfully',
        'area_id': area.id
    }), 201

@parking_bp.route('/slots', methods=['GET'])
def get_all_slots():
    """Get all parking slots with their current status"""
    slots = ParkingSlot.query.all()
    return jsonify([{
        '_id': slot.id,
        'slotNumber': slot.slot_number,
        'status': slot.status,
        'slotType': 'standard',  # You can extend this based on your requirements
        'pricePerHour': 50,  # You can make this dynamic based on slot type
        'preBookingFee': 20,  # You can make this dynamic based on slot type
        'isPreBooked': bool(slot.current_booking and 
                          slot.current_booking.booking_status == 'pre-booked')
    } for slot in slots]), 200

@parking_bp.route('/book/pre', methods=['POST'])
def pre_book_slot():
    """Pre-book a parking slot"""
    data = request.json
    slot = ParkingSlot.query.get_or_404(data['slotId'])
    
    if slot.status != 'available':
        return jsonify({'error': 'Slot is not available'}), 400
        
    # Create pre-booking
    booking = BookedSlot(
        user_id=data['userId'],
        slot_id=slot.id,
        start_time=datetime.fromisoformat(data['startTime']),
        end_time=datetime.fromisoformat(data['endTime']),
        vehicle_number=data['vehicleId'],
        booking_status='pre-booked',
        amount=data.get('amount', 70)  # Base price + pre-booking fee
    )
    
    slot.status = 'pre-booked'
    db.session.add(booking)
    db.session.commit()
    
    return jsonify({
        'message': 'Slot pre-booked successfully',
        'slotId': slot.id,
        'bookingId': booking.id
    }), 201

@parking_bp.route('/book/walkin', methods=['POST'])
def process_walk_in():
    """Process a walk-in booking"""
    data = request.json
    slot = ParkingSlot.query.get_or_404(data['slotId'])
    
    if slot.status != 'available':
        return jsonify({'error': 'Slot is not available'}), 400
    
    # Create walk-in booking
    start_time = datetime.utcnow()
    booking = BookedSlot(
        user_id=data['userId'],
        slot_id=slot.id,
        start_time=start_time,
        end_time=start_time + timedelta(hours=1),  # Default 1-hour booking
        vehicle_number=data['vehicleId'],
        booking_status='active',
        amount=50  # Base price for walk-in
    )
    
    slot.status = 'occupied'
    db.session.add(booking)
    db.session.commit()
    
    return jsonify({
        'message': 'Walk-in processed successfully',
        'slotId': slot.id,
        'bookingId': booking.id
    }), 201 

from werkzeug.utils import secure_filename
from threading import Thread
from parking_updater import background_parking_loop, initialize_parking_data

# parking_bp = Blueprint('parking', __name__)
ASSETS_DIR = os.path.join(os.path.dirname(__file__), '../assets')
thread = Thread(target=background_parking_loop, kwargs={"id": 1})

@parking_bp.route("/upload-video", methods=["POST"])
def upload_video():
    if 'video' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["video"]
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename("carPark2.mp4")
    video_path = os.path.join(ASSETS_DIR, filename)
    file.save(video_path)

    # Restart background thread with the new video
    def run_loop():
        # with current_app.app_context():
        #     initialize_parking_data()
        background_parking_loop(id=1)

    thread.daemon = True
    thread.start()

    return jsonify({"message": "Video uploaded and processing started"}), 200


import pickle

@parking_bp.route('/save-positions', methods=["POST"])
def save_positions():
    data = request.json
    print("DATAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",data)
    positions = data.get("positions", [])  # [[x, y, index, width, height], ...]

    try:
        with open("./assets/CarParkPos3", "wb") as f:
            pickle.dump(positions, f)
            
        return jsonify({"message": "Positions saved successfully"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@parking_bp.route('/save-map2', methods=['POST'])
def save_map2():
    data = request.json
    positions = data.get('positions')
    map_image = data.get('mapImage')
    video_file = data.get('videoFile')

    if not positions or not map_image or not video_file:
        return jsonify({'error': 'Missing data'}), 400

    # Save to DB or filesystem
    # Maybe store in ParkingArea with a reference

    return jsonify({'message': 'Map saved successfully'}), 200

import os
import json
from flask import request, jsonify, current_app
from werkzeug.utils import secure_filename
from models import ParkingMap, ParkingArea
from extensions import db
import base64

@parking_bp.route('/save-map', methods=['POST'])
def save_map():
    positions = request.form.get('positions')
    area_name = request.form.get('areaName')
    map_image = request.form.get('mapImage')
    video_file = request.files.get('videoFile')
    print("positions:",positions)
    print("area_name:",area_name)
    # print("map_image:",map_image)
    print("video_file:",video_file)


    if not positions or not area_name or not map_image or not video_file:
        return jsonify({'error': 'Missing data'}), 400
    
    areas = ParkingArea.query.all()
    for area in areas:
        print("name:",area.name)
        print("id:",area.id)


    area = ParkingArea.query.filter_by(name=area_name).first()
    if not area:
        return jsonify({'error': 'Parking area not found'}), 404

    # Save files
    uploads_dir = os.path.join(current_app.root_path, 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)

    map_image_filename = secure_filename(area_name)
    video_file_filename = secure_filename(area_name)

    map_image_path = os.path.join(uploads_dir, map_image_filename)
    video_file_path = os.path.join(uploads_dir, video_file_filename)

    # map_image is a base64-encoded image frame string, not a file

    # Remove the data URL prefix if present
    if map_image.startswith('data:image'):
        map_image = map_image.split(',', 1)[1]

    with open(map_image_path, "wb") as img_file:
        img_file.write(base64.b64decode(map_image))
    video_file.save(video_file_path)

    # Store map data in DB
    parking_map = ParkingMap(
        area_id=area.id,
        positions_json=positions,
        map_image=map_image_filename,
        video_file=video_file_filename
    )

    db.session.add(parking_map)
    db.session.commit()

    return jsonify({'message': 'Map saved successfully'}), 200

@parking_bp.route('/areas/<int:area_id>', methods=['PUT'])
def update_parking_area(area_id):
    data = request.json
    area = ParkingArea.query.get_or_404(area_id)

    # Validate admin role (assume user_id is sent in data)
    user = User.query.get(data.get('user_id'))
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    area.name = data['name']
    area.total_slots = data['total_slots']
    area.description = data.get('description', '')
    area.status = data.get('status', 'active')
    db.session.commit()
    return jsonify({
        'id': area.id,
        'name': area.name,
        'total_slots': area.total_slots,
        'description': area.description,
        'status': area.status
    }), 200

@parking_bp.route('/areas/<int:area_id>', methods=['DELETE'])
def delete_parking_area(area_id):
    data = request.json or {}
    area = ParkingArea.query.get_or_404(area_id)
    # Validate admin role (assume user_id is sent in data)
    user = User.query.get(data.get('user_id'))
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    db.session.delete(area)
    db.session.commit()
    return jsonify({'message': 'Parking area deleted successfully'}), 200