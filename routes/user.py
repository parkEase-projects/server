from flask import Blueprint, jsonify, request, current_app
from extensions import db
from models import User
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
from datetime import datetime

user_bp = Blueprint('user', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@user_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
            
        return jsonify({
            'username': user.username,
            'email': user.email,
            'phone_number': user.phone_number,
            'profile_image': user.profile_image,
            'role': user.role
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@user_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
            
        data = request.json
        
        # Update fields if provided
        if 'username' in data and data['username'] != user.username:
            # Check if username is already taken
            if User.query.filter_by(username=data['username']).first():
                return jsonify({'error': 'Username already taken'}), 400
            user.username = data['username']
            
        if 'email' in data and data['email'] != user.email:
            # Check if email is already taken
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'error': 'Email already taken'}), 400
            user.email = data['email']
            
        if 'phone_number' in data:
            user.phone_number = data['phone_number']
            
        if 'password' in data:
            user.set_password(data['password'])
            
        db.session.commit()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'username': user.username,
            'email': user.email,
            'phone_number': user.phone_number,
            'profile_image': user.profile_image
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@user_bp.route('/profile/image', methods=['POST'])
@jwt_required()
def upload_profile_image():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
            
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
            
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
            
        if file and allowed_file(file.filename):
            # Create uploads directory if it doesn't exist
            uploads_dir = os.path.join(current_app.root_path, 'uploads', 'profile_images')
            os.makedirs(uploads_dir, exist_ok=True)
            
            # Generate unique filename
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            unique_filename = f"{user.id}_{timestamp}_{filename}"
            
            # Save file
            file_path = os.path.join(uploads_dir, unique_filename)
            file.save(file_path)
            
            # Update user's profile image
            user.profile_image = f"/uploads/profile_images/{unique_filename}"
            db.session.commit()
            
            return jsonify({
                'message': 'Profile image uploaded successfully',
                'profile_image': user.profile_image
            }), 200
        else:
            return jsonify({'error': 'Invalid file type'}), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500 