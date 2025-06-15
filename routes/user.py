from flask import Blueprint, request, jsonify
from extensions import db
from models import User
import random
import string
from utils.email_sender import send_welcome_email

def generate_random_password(length=10):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

user_bp = Blueprint('user', __name__)

@user_bp.route('/users/security', methods=['GET'])
def get_security_staff():
    staff = User.query.filter_by(role='security').all()
    return jsonify([
        {
            'id': s.id,
            'username': s.username,
            'email': s.email,
            'phone': s.phone_number
        } for s in staff
    ]), 200

@user_bp.route('/users/security', methods=['POST'])
def add_security_staff():
    data = request.json
    if User.query.filter((User.username == data['username']) | (User.email == data['email'])).first():
        return jsonify({'error': 'User already exists'}), 400
    password = generate_random_password()
    user = User(
        username=data['username'],
        email=data['email'],
        phone_number=data['phone'],
        role='security'
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    # Send welcome email with password
    try:
        send_welcome_email(user, password=password)
    except Exception as e:
        print(f"Error sending welcome email: {e}")
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'phone': user.phone_number
    }), 201

@user_bp.route('/users/security/<int:user_id>', methods=['DELETE'])
def delete_security_staff(user_id):
    user = User.query.get_or_404(user_id)
    if user.role != 'security':
        return jsonify({'error': 'Not a security staff member'}), 400
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'Security staff deleted successfully'}), 200 