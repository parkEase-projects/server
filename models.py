from extensions import db, bcrypt
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone_number = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='parker')  # 'admin', 'security', 'parker'
    is_active = db.Column(db.Boolean, default=True)  # For security staff management
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    profile_image = db.Column(db.String(200))  # URL or path to profile image
    bookings = db.relationship('BookedSlot', backref='user', lazy=True)
    booking_history = db.relationship('BookingHistory', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_security(self):
        return self.role == 'security'

    @property
    def is_parker(self):
        return self.role == 'parker'

class ParkingArea(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    total_slots = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')  # active, maintenance, closed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    slots = db.relationship('ParkingSlot', backref='area', lazy=True)

class ParkingSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.Integer, nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey('parking_area.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='available')  # available, booked, maintenance
    current_booking = db.relationship('BookedSlot', backref='slot', lazy=True, uselist=False)

    __table_args__ = (db.UniqueConstraint('slot_number', 'area_id', name='unique_slot_area'),)

class BookedSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slot.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    booking_status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    vehicle_number = db.Column(db.String(20))
    amount = db.Column(db.Float)

class BookingHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slot.id'), nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey('parking_area.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    actual_end_time = db.Column(db.DateTime)
    booking_status = db.Column(db.String(20), nullable=False)  # completed, cancelled, expired
    vehicle_number = db.Column(db.String(20))
    amount = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    remarks = db.Column(db.String(200)) 


class ParkingMap(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area_id = db.Column(db.Integer, db.ForeignKey('parking_area.id'), nullable=False)
    positions_json = db.Column(db.Text, nullable=False)  # stores JSON stringified array of positions
    map_image = db.Column(db.String(200), nullable=False)  # path or URL to image
    video_file = db.Column(db.String(200), nullable=False)  # path or URL to video
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    area = db.relationship('ParkingArea', backref=db.backref('maps', lazy=True))

class SecurityCamera(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    camera_url = db.Column(db.String(500), nullable=False)  # URL or path to camera stream
    area_id = db.Column(db.Integer, db.ForeignKey('parking_area.id'), nullable=False)
    status = db.Column(db.String(20), default='active')  # active, maintenance, offline
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    area = db.relationship('ParkingArea', backref=db.backref('cameras', lazy=True))