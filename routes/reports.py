from flask import Blueprint, jsonify, request
from extensions import db
from models import BookedSlot, BookingHistory, User, ParkingArea, ParkingSlot
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from sqlalchemy import func, and_, or_

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        # Get date range from query parameters or default to last 30 days
        end_date = datetime.utcnow()
        days = int(request.args.get('days', 30))
        start_date = end_date - timedelta(days=days)
        
        if user.role == 'admin':
            # Admin gets overall analytics
            analytics = get_admin_analytics(start_date, end_date)
        else:
            # Regular users get their own analytics
            analytics = get_user_analytics(current_user_id, start_date, end_date)
            
        return jsonify(analytics), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_admin_analytics(start_date, end_date):
    # Get daily bookings count
    daily_bookings = db.session.query(
        func.date(BookedSlot.created_at).label('date'),
        func.count().label('count')
    ).filter(
        BookedSlot.created_at.between(start_date, end_date)
    ).group_by(
        func.date(BookedSlot.created_at)
    ).all()
    
    # Get daily revenue
    daily_revenue = db.session.query(
        func.date(BookingHistory.created_at).label('date'),
        func.sum(BookingHistory.amount).label('revenue')
    ).filter(
        BookingHistory.created_at.between(start_date, end_date)
    ).group_by(
        func.date(BookingHistory.created_at)
    ).all()
    
    # Get area usage statistics
    area_usage = db.session.query(
        ParkingArea.name,
        func.count(BookedSlot.id).label('bookings')
    ).join(
        ParkingSlot, ParkingSlot.area_id == ParkingArea.id
    ).join(
        BookedSlot, BookedSlot.slot_id == ParkingSlot.id
    ).filter(
        BookedSlot.created_at.between(start_date, end_date)
    ).group_by(
        ParkingArea.name
    ).all()
    
    # Get user statistics
    user_stats = db.session.query(
        User.username,
        func.count(BookedSlot.id).label('bookings'),
        func.sum(BookingHistory.amount).label('spent')
    ).join(
        BookedSlot, BookedSlot.user_id == User.id
    ).join(
        BookingHistory, BookingHistory.user_id == User.id
    ).filter(
        User.role == 'parker',
        or_(
            BookedSlot.created_at.between(start_date, end_date),
            BookingHistory.created_at.between(start_date, end_date)
        )
    ).group_by(
        User.username
    ).all()
    
    return {
        'daily_bookings': [{'date': str(d.date), 'count': d.count} for d in daily_bookings],
        'daily_revenue': [{'date': str(d.date), 'revenue': float(d.revenue)} for d in daily_revenue],
        'area_usage': [{'area': a.name, 'bookings': a.bookings} for a in area_usage],
        'user_stats': [{
            'username': u.username,
            'bookings': u.bookings,
            'total_spent': float(u.spent) if u.spent else 0
        } for u in user_stats],
        'summary': {
            'total_bookings': sum(d.count for d in daily_bookings),
            'total_revenue': sum(float(d.revenue) for d in daily_revenue) if daily_revenue else 0,
            'active_users': len(user_stats)
        }
    }

def get_user_analytics(user_id, start_date, end_date):
    # Get user's daily bookings
    daily_bookings = db.session.query(
        func.date(BookedSlot.created_at).label('date'),
        func.count().label('count')
    ).filter(
        BookedSlot.user_id == user_id,
        BookedSlot.created_at.between(start_date, end_date)
    ).group_by(
        func.date(BookedSlot.created_at)
    ).all()
    
    # Get user's spending history
    spending_history = db.session.query(
        func.date(BookingHistory.created_at).label('date'),
        func.sum(BookingHistory.amount).label('amount')
    ).filter(
        BookingHistory.user_id == user_id,
        BookingHistory.created_at.between(start_date, end_date)
    ).group_by(
        func.date(BookingHistory.created_at)
    ).all()
    
    # Get user's favorite parking areas
    favorite_areas = db.session.query(
        ParkingArea.name,
        func.count(BookedSlot.id).label('bookings')
    ).join(
        ParkingSlot, ParkingSlot.area_id == ParkingArea.id
    ).join(
        BookedSlot, BookedSlot.slot_id == ParkingSlot.id
    ).filter(
        BookedSlot.user_id == user_id,
        BookedSlot.created_at.between(start_date, end_date)
    ).group_by(
        ParkingArea.name
    ).all()
    
    # Calculate summary statistics
    total_bookings = sum(d.count for d in daily_bookings)
    total_spent = sum(float(s.amount) for s in spending_history) if spending_history else 0
    avg_booking_value = total_spent / total_bookings if total_bookings > 0 else 0
    
    return {
        'daily_bookings': [{'date': str(d.date), 'count': d.count} for d in daily_bookings],
        'spending_history': [{'date': str(d.date), 'amount': float(d.amount)} for d in spending_history],
        'favorite_areas': [{'area': a.name, 'bookings': a.bookings} for a in favorite_areas],
        'summary': {
            'total_bookings': total_bookings,
            'total_spent': total_spent,
            'average_booking_value': avg_booking_value
        }
    } 