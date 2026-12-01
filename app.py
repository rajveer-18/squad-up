import os
import secrets
from datetime import date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User, Turf, Slot, Booking  # Import models from models.py
from models import Community, CommunityMember, CommunityMessage, Favourite, Notification


app = Flask(__name__)
# Secret key comes from the SECRET_KEY environment variable.
# If it is not set (local development), a random key is generated at startup.
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///turf_booking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)  # Initialize the database with the app

# Create tables when the app starts (works for both 'python app.py' and 'flask run')
with app.app_context():
    db.create_all()


# Helper Function to Check if User is Logged In
def is_logged_in():
    return 'user_id' in session


# ---------------- Sports image for each turf ----------------
# Picks a photo from static/ based on the sport mentioned in the turf name or description
FOOTBALL_IMAGES = ['3.png', '4.png']
OTHER_IMAGES = ['4.png', '3.png', '1.png', '5.png', 'image2.png']

def turf_image(turf, index=0):
    text = (turf.name + ' ' + (turf.description or '')).lower()
    if 'tennis' in text or 'badminton' in text:
        return 'image2.png'
    if 'cricket' in text:
        return '1.png'
    if 'basket' in text:
        return '5.png'
    if 'football' in text or 'soccer' in text:
        return FOOTBALL_IMAGES[index % len(FOOTBALL_IMAGES)]
    return OTHER_IMAGES[index % len(OTHER_IMAGES)]

app.jinja_env.globals['turf_image'] = turf_image


# Routes
@app.route('/')
def home():
    # Check if the user has seen the animation using a query parameter or session
    if 'has_seen_animation' not in session:
        return redirect(url_for('animation'))

    # If the animation has already been seen, render the index page
    return render_template('index.html', turfs=Turf.query.all())


@app.route('/animation')
def animation():
    # Render the animation page
    return render_template('animation.html')


@app.route('/index')
def index():
    return render_template('index.html', turfs=Turf.query.all())

@app.route('/set_animation_seen', methods=['POST'])
def set_animation_seen():
    session['has_seen_animation'] = True
    return '', 204  # No content response


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("You need to log in first!", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        is_owner = True if request.form.get('is_owner') == 'on' else False

        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))

        new_user = User(username=username, email=email, password=generate_password_hash(password),
                        is_owner=is_owner)
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_owner'] = user.is_owner
            flash('Login successful!', 'success')
            return redirect(url_for('owner_dashboard' if user.is_owner else 'player_dashboard'))
        else:
            flash('Invalid credentials!', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('is_owner', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))


# Owner Dashboard
@app.route('/owner/dashboard')
def owner_dashboard():
    if not is_logged_in() or not session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    owner_id = session['user_id']
    turfs = Turf.query.filter_by(owner_id=owner_id).all()
    turf_ids = [t.id for t in turfs]
    owner_bookings = Booking.query.filter(Booking.turf_id.in_(turf_ids)).all() if turf_ids else []

    pending = [b for b in owner_bookings if b.status == 'Pending']
    approved = [b for b in owner_bookings if b.status in ('Approved', 'Confirmed')]
    stats = {
        'turfs': len(turfs),
        'pending': len(pending),
        'approved': len(approved),
        'earnings': sum(b.turf.price_per_hour for b in approved),
    }
    # All bookings for my turfs: pending requests first, then the newest ones
    recent = sorted(owner_bookings, key=lambda b: (b.status != 'Pending', -b.id))[:10]
    return render_template('owner_dashboard.html', turfs=turfs, stats=stats, recent=recent)


# Helper: check that a booking belongs to one of the logged-in owner's turfs
def owner_booking_or_none(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.turf.owner_id != session.get('user_id'):
        return None
    return booking


# Owner: all booking requests with status filter
@app.route('/owner/requests')
def owner_requests():
    if not is_logged_in() or not session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    status = request.args.get('status', 'Pending')
    turf_ids = [t.id for t in Turf.query.filter_by(owner_id=session['user_id']).all()]
    query = Booking.query.filter(Booking.turf_id.in_(turf_ids))
    if status == 'Approved':
        query = query.filter(Booking.status.in_(['Approved', 'Confirmed']))
    elif status != 'All':
        query = query.filter_by(status=status)
    bookings = query.order_by(Booking.id.desc()).all() if turf_ids else []
    return render_template('owner_requests.html', bookings=bookings, status=status)


# Owner: approve a booking request
@app.route('/owner/booking/<int:booking_id>/approve', methods=['POST'])
def approve_booking(booking_id):
    if not is_logged_in() or not session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    booking = owner_booking_or_none(booking_id)
    if not booking:
        flash("Booking not found.", "danger")
    elif booking.status != 'Pending':
        flash("This request has already been processed.", "danger")
    else:
        booking.status = 'Approved'
        db.session.commit()
        notify(booking.user_id, f"Your booking is FINAL! {booking.turf.name} ({booking.turf.location}) "
                                f"on {booking.date.strftime('%d-%m-%Y')}, slot {booking.slot_time} has been approved by the owner.")
        flash(f"Booking approved for {booking.user.username} ({booking.slot_time}).", "success")
    return redirect(request.referrer or url_for('owner_requests'))


# Owner: reject a booking request (slot becomes free again)
@app.route('/owner/booking/<int:booking_id>/reject', methods=['POST'])
def reject_booking(booking_id):
    if not is_logged_in() or not session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    booking = owner_booking_or_none(booking_id)
    if not booking:
        flash("Booking not found.", "danger")
    elif booking.status != 'Pending':
        flash("This request has already been processed.", "danger")
    else:
        reason = request.form.get('reason', '').strip()
        booking.status = 'Rejected'
        for slot in booking.slots:
            slot.is_booked = False
            slot.player_id = None
            slot.booking_id = None
        db.session.commit()
        msg = f"Your booking request for {booking.turf.name}, slot {booking.slot_time} was rejected by the owner."
        if reason:
            msg += f" Reason: {reason}"
        notify(booking.user_id, msg)
        flash(f"Booking rejected for {booking.user.username} ({booking.slot_time}).", "success")
    return redirect(request.referrer or url_for('owner_requests'))


@app.route('/owner/add_turf', methods=['GET', 'POST'])
def add_turf():
    if not is_logged_in() or not session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        location = request.form['location']
        price_per_hour = float(request.form['price_per_hour'])
        description = request.form['description']

        new_turf = Turf(name=name, location=location, price_per_hour=price_per_hour, description=description,
                        owner_id=session['user_id'])
        db.session.add(new_turf)
        db.session.commit()
        create_slots_for_turf(new_turf.id) 
        flash('Turf added successfully!', 'success')
        return redirect(url_for('owner_dashboard'))
    return render_template('add_turf.html')

#helper function to create slot
def create_slots_for_turf(turf_id):
    time_slots = [
        f"{hour:02d}:00 - {hour:02d}:50" for hour in range(24)
    ]
    for start_time in time_slots:
        new_slot = Slot(turf_id=turf_id, start_time=start_time)
        db.session.add(new_slot)
    db.session.commit()


#turf details route
@app.route('/owner_dashboard/turf/<int:turf_id>', methods=['GET', 'POST'])
@login_required
def turf_details(turf_id):
    turf = Turf.query.get(turf_id)
    if not turf or turf.owner_id != session['user_id']:
        flash("Unauthorized access.", "danger")
        return redirect(url_for('owner_dashboard'))

    slots = Slot.query.filter_by(turf_id=turf_id).order_by(Slot.start_time).all()

    if request.method == 'POST':
        slot_id = request.form.get('slot_id')
        action = request.form.get('action')
        slot = Slot.query.get(slot_id)

        if slot and slot.turf_id == turf_id:
            if action == 'block':
                slot.is_blocked = True
            elif action == 'unblock':
                slot.is_blocked = False
            db.session.commit()
            flash("Slot status updated successfully.", "success")
        else:
            flash("Invalid slot ID.", "danger")
        return redirect(url_for('turf_details', turf_id=turf_id))

    return render_template('turf_details.html', turf=turf, slots=slots)



# Player Dashboard
@app.route('/player/dashboard')
def player_dashboard():
    if not is_logged_in() or session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    turfs = Turf.query.all()
    my_bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(Booking.id.desc()).limit(5).all()
    return render_template('player_dashboard.html', turfs=turfs, my_bookings=my_bookings)


#book turf route

# @app.route('/player/book/<int:turf_id>', methods=['GET', 'POST'])
# def book_turf(turf_id):
#     if not is_logged_in() or session.get('is_owner'):
#         flash('Unauthorized access!', 'danger')
#         return redirect(url_for('login'))

#     turf = Turf.query.get_or_404(turf_id)
#     slots = Slot.query.filter_by(turf_id=turf_id, is_booked=False).order_by(Slot.start_time).all()

#     if request.method == 'POST':
#         selected_slots = request.form.getlist('slot_ids')  # Get selected slot IDs
#         for slot_id in selected_slots:
#             slot = Slot.query.get(slot_id)
#             if slot and not slot.is_booked:
#                 slot.is_booked = True
#                 slot.player_id = session['user_id']  # Link slot to the player
#         db.session.commit()
#         flash('Turf slots booked successfully!', 'success')
#         return redirect(url_for('player_dashboard'))

#     return render_template('book_turf.html', turf=turf, slots=slots)

@app.route('/player/book/<int:turf_id>', methods=['GET', 'POST'])
def book_turf(turf_id):
    if not is_logged_in() or session.get('is_owner'):
        flash('Unauthorized access!', 'danger')
        return redirect(url_for('login'))

    turf = Turf.query.get_or_404(turf_id)
    slots = Slot.query.filter_by(turf_id=turf_id, is_booked=False, is_blocked=False).order_by(Slot.start_time).all()

    if request.method == 'POST':
        selected_slots = request.form.getlist('slot_ids')  # Get selected slot IDs
        if not selected_slots:  # Check if no slots are selected
            flash("You must select at least one slot to book!", "danger")
            return redirect(url_for('book_turf', turf_id=turf_id))

        booked_slots = []
        for slot_id in selected_slots:
            slot = Slot.query.get(slot_id)
            if slot and not slot.is_booked:
                slot.is_booked = True
                slot.player_id = session['user_id']  # Link slot to the player
                booked_slots.append(slot.start_time)
                # Record the booking request (owner must approve it)
                booking = Booking(user_id=session['user_id'], turf_id=turf.id, date=date.today(),
                                  slot_time=slot.start_time, status='Pending')
                db.session.add(booking)
                db.session.flush()
                slot.booking_id = booking.id
        db.session.commit()

        if booked_slots:
            player = db.session.get(User, session['user_id'])
            notify(session['user_id'], f"Booking request sent to the owner of {turf.name} for "
                                       f"{len(booked_slots)} slot(s). You will be notified once it is approved.")
            notify(turf.owner_id, f"New booking request from {player.username} for {turf.name}: "
                                  f"{', '.join(booked_slots)}. Please approve or reject it.")

        # Store confirmation data
        session['confirmation'] = {
            'turf_name': turf.name,
            'turf_location': turf.location,
            'price_per_hour': turf.price_per_hour,
            'booked_slots': booked_slots,
            'status': 'Pending',
        }

        return redirect(url_for('booking_confirmation'))

    return render_template('book_turf.html', turf=turf, slots=slots)


@app.route('/player/confirmation')
def booking_confirmation():
    if 'confirmation' not in session:
        flash("No booking details found!", "danger")
        return redirect(url_for('player_dashboard'))

    confirmation = session.pop('confirmation')  # Retrieve and remove confirmation details
    return render_template('booking_confirmation.html', confirmation=confirmation)


    #update slot status
    
def update_slot_status(slot_id, is_booked, player_id=None):
    slot = Slot.query.get(slot_id)
    if slot:
        slot.is_booked = is_booked
        slot.player_id = player_id if is_booked else None
        db.session.commit()


# ===============================================================
#  SQUAD UP SPORTS PORTAL - Community, History, Notifications,
#  Messages, Favourites, Help & Support, About Us
# ===============================================================

# Helper: create a notification for a user
def notify(user_id, text):
    db.session.add(Notification(user_id=user_id, text=text))
    db.session.commit()


# Helper: only logged-in players can open portal pages
def player_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_logged_in():
            flash("You need to log in first!", "danger")
            return redirect(url_for('login'))
        if session.get('is_owner'):
            flash("This page is only for players.", "danger")
            return redirect(url_for('owner_dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# Make current user, unread notifications and pending requests available in all templates
@app.context_processor
def inject_user():
    user, unread, pending = None, 0, 0
    if is_logged_in():
        user = db.session.get(User, session['user_id'])
        unread = Notification.query.filter_by(user_id=session['user_id'], is_read=False).count()
        if session.get('is_owner'):
            turf_ids = [t.id for t in Turf.query.filter_by(owner_id=session['user_id']).all()]
            if turf_ids:
                pending = Booking.query.filter(Booking.turf_id.in_(turf_ids), Booking.status == 'Pending').count()
    return dict(current_user=user, unread_count=unread, pending_count=pending, turf_photo=turf_photo)


# Helper: photo for turf cards inside the portal (same as the home page cards)
def turf_photo(turf):
    return url_for('static', filename=turf_image(turf, turf.id - 1))


def is_member(community_id, user_id):
    return CommunityMember.query.filter_by(community_id=community_id, user_id=user_id).first() is not None


# ---------------- About Us (public) ----------------
@app.route('/about')
def about():
    return render_template('about.html')


# ---------------- Book a Turf (search turfs) ----------------
@app.route('/player/turfs')
@player_required
def search_turfs():
    q = request.args.get('q', '').strip()
    query = Turf.query
    if q:
        query = query.filter((Turf.name.ilike(f'%{q}%')) | (Turf.location.ilike(f'%{q}%')))
    turfs = query.all()
    fav_ids = {f.turf_id for f in Favourite.query.filter_by(user_id=session['user_id']).all()}
    return render_template('search_turfs.html', turfs=turfs, q=q, fav_ids=fav_ids)


# ---------------- Join Community ----------------
@app.route('/join-community', methods=['GET', 'POST'])
@player_required
def join_community():
    user_id = session['user_id']

    if request.method == 'POST':
        community = db.session.get(Community, request.form.get('community_id', type=int))
        if not community:
            flash("Community not found.", "danger")
        elif is_member(community.id, user_id):
            flash(f"You are already a member of {community.name}.", "danger")
        elif len(community.members) >= community.max_players:
            flash(f"{community.name} is full.", "danger")
        else:
            db.session.add(CommunityMember(community_id=community.id, user_id=user_id))
            db.session.commit()
            notify(user_id, f"You joined {community.name}.")
            if community.creator_id != user_id:
                notify(community.creator_id, f"A new player joined your community {community.name}.")
            flash(f"You joined {community.name}!", "success")
        return redirect(url_for('join_community', q=request.args.get('q', '')))

    q = request.args.get('q', '').strip()
    query = Community.query
    if q:
        query = query.filter((Community.name.ilike(f'%{q}%')) | (Community.sport.ilike(f'%{q}%')))
    communities = query.order_by(Community.id.desc()).all()
    joined_ids = {m.community_id for m in CommunityMember.query.filter_by(user_id=user_id).all()}
    return render_template('join_community.html', communities=communities, q=q, joined_ids=joined_ids)


# ---------------- Create Community ----------------
@app.route('/create-community', methods=['GET', 'POST'])
@player_required
def create_community():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        sport = request.form.get('sport', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        max_players = request.form.get('max_players', type=int)

        if not name or not sport:
            flash("Community name and sport are required.", "danger")
            return render_template('create_community.html', form=request.form)
        if max_players is None or max_players < 2 or max_players > 50:
            flash("Maximum players must be between 2 and 50.", "danger")
            return render_template('create_community.html', form=request.form)
        if Community.query.filter(Community.name.ilike(name)).first():
            flash("A community with this name already exists.", "danger")
            return render_template('create_community.html', form=request.form)

        community = Community(name=name, sport=sport, location=location, description=description,
                              max_players=max_players, creator_id=session['user_id'])
        db.session.add(community)
        db.session.commit()
        # Creator automatically becomes the first member
        db.session.add(CommunityMember(community_id=community.id, user_id=session['user_id']))
        db.session.commit()
        notify(session['user_id'], f"Community {community.name} created successfully.")
        flash("Community created successfully!", "success")
        return redirect(url_for('my_communities'))

    return render_template('create_community.html', form={})


# ---------------- My Communities ----------------
@app.route('/my_communities')
@player_required
def my_communities():
    user_id = session['user_id']
    created = Community.query.filter_by(creator_id=user_id).all()
    joined = [m.community for m in CommunityMember.query.filter_by(user_id=user_id).all()
              if m.community.creator_id != user_id]
    return render_template('my_communities.html', created=created, joined=joined)


@app.route('/community/<int:community_id>/leave', methods=['POST'])
@player_required
def leave_community(community_id):
    community = Community.query.get_or_404(community_id)
    if community.creator_id == session['user_id']:
        flash("The creator cannot leave the community.", "danger")
    else:
        member = CommunityMember.query.filter_by(community_id=community_id, user_id=session['user_id']).first()
        if member:
            db.session.delete(member)
            db.session.commit()
            flash(f"You left {community.name}.", "success")
    return redirect(url_for('my_communities'))


# ---------------- Community details + group chat ----------------
@app.route('/community/<int:community_id>', methods=['GET', 'POST'])
@player_required
def community_detail(community_id):
    community = Community.query.get_or_404(community_id)
    member = is_member(community_id, session['user_id'])

    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        if not member:
            flash("Only members can send messages.", "danger")
        elif not text:
            flash("Message cannot be empty.", "danger")
        else:
            db.session.add(CommunityMessage(community_id=community_id, user_id=session['user_id'], text=text[:500]))
            db.session.commit()
        return redirect(url_for('community_detail', community_id=community_id))

    messages = CommunityMessage.query.filter_by(community_id=community_id).order_by(CommunityMessage.created_at).all()
    return render_template('community_detail.html', community=community, member=member, messages=messages)


# ---------------- Messages (all my community chats) ----------------
@app.route('/messages')
@player_required
def messages():
    chats = []
    for m in CommunityMember.query.filter_by(user_id=session['user_id']).all():
        last = CommunityMessage.query.filter_by(community_id=m.community_id) \
            .order_by(CommunityMessage.created_at.desc()).first()
        chats.append({'community': m.community, 'last': last})
    return render_template('messages.html', chats=chats)


# ---------------- Booking History ----------------
@app.route('/history')
@player_required
def history():
    bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(Booking.id.desc()).all()
    total = sum(b.turf.price_per_hour for b in bookings if b.status in ('Approved', 'Confirmed'))
    return render_template('history.html', bookings=bookings, total=total)


# Player: cancel own booking request while it is still pending
@app.route('/booking/<int:booking_id>/cancel', methods=['POST'])
@player_required
def cancel_booking(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.user_id != session['user_id']:
        flash("Booking not found.", "danger")
    elif booking.status != 'Pending':
        flash("Only pending requests can be cancelled.", "danger")
    else:
        booking.status = 'Cancelled'
        for slot in booking.slots:
            slot.is_booked = False
            slot.player_id = None
            slot.booking_id = None
        db.session.commit()
        notify(booking.turf.owner_id, f"{booking.user.username} cancelled the booking request for "
                                      f"{booking.turf.name}, slot {booking.slot_time}.")
        flash("Booking request cancelled.", "success")
    return redirect(url_for('history'))


# ---------------- Notifications (players and owners) ----------------
@app.route('/notifications', methods=['GET', 'POST'])
@login_required
def notifications():
    if request.method == 'POST':
        Notification.query.filter_by(user_id=session['user_id'], is_read=False).update({'is_read': True})
        db.session.commit()
        flash("All notifications marked as read.", "success")
        return redirect(url_for('notifications'))
    items = Notification.query.filter_by(user_id=session['user_id']).order_by(Notification.id.desc()).all()
    return render_template('notifications.html', items=items)


# ---------------- Favourites ----------------
@app.route('/favourites')
@player_required
def favourites():
    favs = Favourite.query.filter_by(user_id=session['user_id']).all()
    return render_template('favourites.html', favs=favs)


@app.route('/favourite/<int:turf_id>', methods=['POST'])
@player_required
def toggle_favourite(turf_id):
    turf = Turf.query.get_or_404(turf_id)
    fav = Favourite.query.filter_by(user_id=session['user_id'], turf_id=turf_id).first()
    if fav:
        db.session.delete(fav)
        flash(f"{turf.name} removed from favourites.", "success")
    else:
        db.session.add(Favourite(user_id=session['user_id'], turf_id=turf_id))
        flash(f"{turf.name} added to favourites.", "success")
    db.session.commit()
    return redirect(request.referrer or url_for('search_turfs'))


# ---------------- Help & Support ----------------
@app.route('/help', methods=['GET', 'POST'])
@player_required
def help_support():
    if request.method == 'POST':
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        if not subject or not message:
            flash("Please fill both subject and message.", "danger")
        else:
            notify(session['user_id'], f"Support request received: {subject}")
            flash("Your request has been sent. Our team will contact you soon.", "success")
        return redirect(url_for('help_support'))
    return render_template('help.html')


# Database creation logic
if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create all tables in the database
        print("Database and tables created successfully!")
    # Debug mode only when FLASK_DEBUG=1 is set
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')