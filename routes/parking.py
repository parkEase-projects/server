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