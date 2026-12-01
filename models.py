from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# User Model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # stores a hash, never the plain password
    is_owner = db.Column(db.Boolean, default=False)
    turfs = db.relationship('Turf', backref='owner', lazy=True)


# Turf Model
class Turf(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    price_per_hour = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    slots = db.relationship('Slot', backref='turf', lazy=True)


# Booking Model
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    turf_id = db.Column(db.Integer, db.ForeignKey('turf.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    slot_time = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='Pending')  # Pending, Confirmed, Canceled
    user = db.relationship('User', backref='bookings')
    turf = db.relationship('Turf', backref='bookings')


# Slot Model
class Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    turf_id = db.Column(db.Integer, db.ForeignKey('turf.id'), nullable=False)
    start_time = db.Column(db.String(20), nullable=False)
    is_blocked = db.Column(db.Boolean, default=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=True)  # Optional if not booked
    booking = db.relationship('Booking', backref='slots')
    is_booked = db.Column(db.Boolean, default=False)
    player_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)


# ---------------------------------------------------------------
# Community module (Squad Up Sports Portal)
# ---------------------------------------------------------------

# Community / Team Model
class Community(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    sport = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    max_players = db.Column(db.Integer, nullable=False, default=11)
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    creator = db.relationship('User', backref='created_communities')
    members = db.relationship('CommunityMember', backref='community', lazy=True,
                              cascade='all, delete-orphan')
    messages = db.relationship('CommunityMessage', backref='community', lazy=True,
                               cascade='all, delete-orphan')


# Community Membership Model
class CommunityMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey('community.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.now)
    user = db.relationship('User', backref='memberships')


# Community (group chat) Message Model
class CommunityMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    community_id = db.Column(db.Integer, db.ForeignKey('community.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    text = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    user = db.relationship('User')


# Favourite Turf Model
class Favourite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    turf_id = db.Column(db.Integer, db.ForeignKey('turf.id'), nullable=False)
    turf = db.relationship('Turf')


# Notification Model
class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    text = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_read = db.Column(db.Boolean, default=False)
