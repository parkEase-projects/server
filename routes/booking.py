from flask import Blueprint, jsonify, request
from extensions import db
from models import BookedSlot, BookingHistory, User, ParkingArea, ParkingSlot
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from sqlalchemy import and_, or_

booking_bp = Blueprint('booking', __name__)

@booking_bp.route('/bookings/user', methods=['GET'])
@jwt_required()
def get_user_bookings():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        # Get query parameters for filtering
        status = request.args.get('status', 'all')  # all, active, completed, upcoming
        
        # Base query for booked slots
        active_bookings = BookedSlot.query.filter_by(user_id=current_user_id)
        history_bookings = BookingHistory.query.filter_by(user_id=current_user_id)
        
        now = datetime.utcnow()
        
        if status == 'active':
            # Only currently active bookings
            bookings = active_bookings.filter(
                and_(
                    BookedSlot.start_time <= now,
                    BookedSlot.end_time >= now
                )
            ).all()
        elif status == 'upcoming':
            # Future bookings
            bookings = active_bookings.filter(BookedSlot.start_time > now).all()
        elif status == 'completed':
            # Past bookings from history
            bookings = history_bookings.filter_by(booking_status='completed').all()
        else:
            # All bookings
            active = active_bookings.all()
            history = history_bookings.all()
            bookings = active + history
        
        booking_list = []
        for booking in bookings:
            slot = ParkingSlot.query.get(booking.slot_id)
            area = ParkingArea.query.get(slot.area_id)
            
            booking_data = {
                'id': booking.id,
                'slot_number': slot.slot_number,
                'area_name': area.name,
                'start_time': booking.start_time.isoformat(),
                'end_time': booking.end_time.isoformat(),
                'amount': booking.amount,
                'status': booking.booking_status if hasattr(booking, 'booking_status') else 'active'
            }
            booking_list.append(booking_data)
        
        return jsonify({
            'bookings': booking_list,
            'total_bookings': len(booking_list)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/bookings/all', methods=['GET'])
@jwt_required()
def get_all_bookings():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        # Only admin and security can view all bookings
        if user.role not in ['admin', 'security']:
            return jsonify({'error': 'Unauthorized access'}), 403
            
        # Get query parameters
        status = request.args.get('status', 'all')
        user_id = request.args.get('user_id')
        
        # Base queries
        active_query = BookedSlot.query
        history_query = BookingHistory.query
        
        # Filter by user if specified
        if user_id:
            active_query = active_query.filter_by(user_id=user_id)
            history_query = history_query.filter_by(user_id=user_id)
        
        now = datetime.utcnow()
        
        if status == 'active':
            bookings = active_query.filter(
                and_(
                    BookedSlot.start_time <= now,
                    BookedSlot.end_time >= now
                )
            ).all()
        elif status == 'upcoming':
            bookings = active_query.filter(BookedSlot.start_time > now).all()
        elif status == 'completed':
            bookings = history_query.filter_by(booking_status='completed').all()
        else:
            active = active_query.all()
            history = history_query.all()
            bookings = active + history
        
        booking_list = []
        for booking in bookings:
            slot = ParkingSlot.query.get(booking.slot_id)
            area = ParkingArea.query.get(slot.area_id)
            user = User.query.get(booking.user_id)
            
            booking_data = {
                'id': booking.id,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                },
                'slot_number': slot.slot_number,
                'area_name': area.name,
                'start_time': booking.start_time.isoformat(),
                'end_time': booking.end_time.isoformat(),
                'amount': booking.amount,
                'status': booking.booking_status if hasattr(booking, 'booking_status') else 'active'
            }
            booking_list.append(booking_data)
        
        return jsonify({
            'bookings': booking_list,
            'total_bookings': len(booking_list)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        now = datetime.utcnow()
        
        # Base statistics
        if user.role in ['admin', 'security']:
            # For admin and security: show overall statistics
            active_bookings = BookedSlot.query.filter(
                and_(
                    BookedSlot.start_time <= now,
                    BookedSlot.end_time >= now
                )
            ).count()
            
            total_revenue = db.session.query(
                db.func.sum(BookingHistory.amount)
            ).scalar() or 0
            
            total_users = User.query.filter_by(role='parker').count()
            available_slots = ParkingSlot.query.filter_by(status='available').count()
            
            stats = {
                'active_bookings': active_bookings,
                'total_revenue': float(total_revenue),
                'total_users': total_users,
                'available_slots': available_slots,
                'recent_bookings': get_recent_bookings(limit=5)
            }
        else:
            # For regular users: show personal statistics
            user_active_bookings = BookedSlot.query.filter(
                and_(
                    BookedSlot.user_id == current_user_id,
                    BookedSlot.start_time <= now,
                    BookedSlot.end_time >= now
                )
            ).count()
            
            user_total_bookings = (
                BookedSlot.query.filter_by(user_id=current_user_id).count() +
                BookingHistory.query.filter_by(user_id=current_user_id).count()
            )
            
            user_total_spent = db.session.query(
                db.func.sum(BookingHistory.amount)
            ).filter_by(user_id=current_user_id).scalar() or 0
            
            stats = {
                'active_bookings': user_active_bookings,
                'total_bookings': user_total_bookings,
                'total_spent': float(user_total_spent),
                'recent_bookings': get_recent_bookings(user_id=current_user_id, limit=5)
            }
        
        return jsonify(stats), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_recent_bookings(user_id=None, limit=5):
    try:
        # Base query for both active and history bookings
        active_query = BookedSlot.query
        history_query = BookingHistory.query
        
        if user_id:
            active_query = active_query.filter_by(user_id=user_id)
            history_query = history_query.filter_by(user_id=user_id)
        
        # Get recent bookings from both tables
        active_bookings = active_query.order_by(BookedSlot.created_at.desc()).limit(limit).all()
        history_bookings = history_query.order_by(BookingHistory.created_at.desc()).limit(limit).all()
        
        # Combine and sort
        all_bookings = active_bookings + history_bookings
        all_bookings.sort(key=lambda x: x.created_at, reverse=True)
        
        # Take only the first 'limit' bookings
        recent_bookings = all_bookings[:limit]
        
        booking_list = []
        for booking in recent_bookings:
            slot = ParkingSlot.query.get(booking.slot_id)
            area = ParkingArea.query.get(slot.area_id)
            user = User.query.get(booking.user_id)
            
            booking_data = {
                'id': booking.id,
                'user': {
                    'username': user.username,
                    'email': user.email
                },
                'slot_number': slot.slot_number,
                'area_name': area.name,
                'start_time': booking.start_time.isoformat(),
                'end_time': booking.end_time.isoformat(),
                'amount': booking.amount,
                'status': booking.booking_status if hasattr(booking, 'booking_status') else 'active'
            }
            booking_list.append(booking_data)
        
        return booking_list
        
    except Exception as e:
        print(f"Error in get_recent_bookings: {e}")
        return [] 