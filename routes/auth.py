from flask import Blueprint, request, jsonify
from extensions import db, bcrypt
from models import User
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from utils.email_sender import send_welcome_email, send_password_change_email
from utils.validation import validate_email, validate_phone

load_dotenv()

auth_bp = Blueprint('auth', __name__)

# Store OTPs temporarily (in production, use Redis or similar)
otps = {}

def send_email(to_email, otp):
    sender_email = os.getenv('EMAIL_USER')
    sender_password = os.getenv('EMAIL_PASSWORD')
    email_host = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
    email_port = int(os.getenv('EMAIL_PORT', 587))
    
    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = to_email
    message["Subject"] = "Password Reset OTP - ParkEase"
    
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; padding: 20px;">
        <h2 style="color: #1976d2;">ParkEase Password Reset</h2>
        <p>Your OTP for password reset is:</p>
        <h1 style="color: #1976d2; font-size: 32px; letter-spacing: 5px; padding: 10px; background-color: #f5f5f5; display: inline-block; border-radius: 5px;">{otp}</h1>
        <p>This OTP will expire in 10 minutes.</p>
        <p style="color: #666;">If you didn't request this, please ignore this email.</p>
        <hr>
        <p style="color: #666; font-size: 12px;">This is an automated message, please do not reply.</p>
    </body>
    </html>
    """
    
    message.attach(MIMEText(body, "html"))
    
    try:
        with smtplib.SMTP(email_host, email_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(message)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter((User.username == data['username']) | (User.email == data['email'])).first():
        return jsonify({'error': 'User already exists'}), 400
    user = User(
        username=data['username'],
        email=data['email'],
        phone_number=data['phoneNumber'],
        role=data.get('role', 'parker')
    )
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    
    # Send welcome email
    try:
        send_welcome_email(user)
    except Exception as e:
        print(f"Error sending welcome email: {e}")
        # Continue with registration even if email fails
    
    return jsonify({'message': 'Registration successful'}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    identifier = data.get('username') or data.get('email')
    user = User.query.filter((User.username == identifier) | (User.email == identifier)).first()
    if user and user.check_password(data['password']):
        return jsonify({
            'message': 'Login successful',
            'user': {
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'phoneNumber': user.phone_number
            }
        }), 200
    return jsonify({'error': 'Invalid credentials'}), 401

@auth_bp.route('/profile', methods=['GET'])
def get_profile():
    data = request.json
    user = User.query.filter_by(username=data['username']).first()
    if user:
        return jsonify({
            'user': {
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'phoneNumber': user.phone_number
            }
        }), 200
    return jsonify({'error': 'User not found'}), 404

@auth_bp.route('/profile/update', methods=['PUT'])
def update_profile():
    data = request.json
    user = User.query.filter_by(username=data['username']).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Validate email format
    if 'email' in data:
        email_error = validate_email(data['email'])
        if email_error:
            return jsonify({'error': email_error}), 400

    # Validate phone number format
    if 'phoneNumber' in data:
        phone_error = validate_phone(data['phoneNumber'])
        if phone_error:
            return jsonify({'error': phone_error}), 400

    # Check if email is being changed and is not already taken
    if 'email' in data and data['email'] != user.email:
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already in use'}), 400
        user.email = data['email']

    # Check if phone number is being changed and is not already taken
    if 'phoneNumber' in data and data['phoneNumber'] != user.phone_number:
        if User.query.filter_by(phone_number=data['phoneNumber']).first():
            return jsonify({'error': 'Phone number already in use'}), 400
        user.phone_number = data['phoneNumber']

    # Update password if provided
    if 'password' in data and data['password']:
        # Add password validation if needed
        user.set_password(data['password'])
        # Send password change notification
        try:
            send_password_change_email(user)
        except Exception as e:
            print(f"Error sending password change email: {e}")
            # Continue with password update even if email fails

    db.session.commit()
    return jsonify({
        'message': 'Profile updated successfully',
        'user': {
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'phoneNumber': user.phone_number
        }
    }), 200

@auth_bp.route('/profile/delete', methods=['DELETE'])
def delete_account():
    data = request.json
    user = User.query.filter_by(username=data['username']).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'Account deleted successfully'}), 200

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    data = request.json
    email = data.get('email')
    
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({'error': 'No account found with this email'}), 404
    
    # Generate 6-digit OTP
    otp = str(random.randint(100000, 999999))
    
    # Store OTP with timestamp
    otps[email] = {
        'otp': otp,
        'timestamp': datetime.utcnow(),
        'attempts': 0
    }
    
    # Send OTP via email
    if send_email(email, otp):
        return jsonify({'message': 'OTP sent successfully'}), 200
    else:
        return jsonify({'error': 'Failed to send OTP'}), 500

@auth_bp.route('/verify-otp', methods=['POST'])
def verify_otp():
    data = request.json
    email = data.get('email')
    submitted_otp = data.get('otp')
    
    if email not in otps:
        return jsonify({'error': 'No OTP request found'}), 400
    
    otp_data = otps[email]
    
    # Check if OTP is expired (10 minutes)
    if datetime.utcnow() - otp_data['timestamp'] > timedelta(minutes=10):
        del otps[email]
        return jsonify({'error': 'OTP expired'}), 400
    
    # Check attempts
    if otp_data['attempts'] >= 3:
        del otps[email]
        return jsonify({'error': 'Too many attempts. Please request a new OTP'}), 400
    
    # Increment attempts
    otp_data['attempts'] += 1
    
    if submitted_otp != otp_data['otp']:
        return jsonify({'error': 'Invalid OTP'}), 400
    
    # OTP is valid
    del otps[email]
    return jsonify({'message': 'OTP verified successfully'}), 200

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    data = request.json
    email = data.get('email')
    new_password = data.get('password')
    
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    user.set_password(new_password)
    db.session.commit()
    
    # Send password change notification
    try:
        send_password_change_email(user)
    except Exception as e:
        print(f"Error sending password change email: {e}")
        # Continue with password reset even if email fails
    
    return jsonify({'message': 'Password reset successfully'}), 200 