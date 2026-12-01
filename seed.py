"""
Fills the database with demo data (same turf and team names as the project screenshots).
Run once:  python seed.py
WARNING: this deletes the existing data in turf_booking.db and creates it again.
"""
from werkzeug.security import generate_password_hash

from app import app, create_slots_for_turf
from models import db, User, Turf, Community, CommunityMember, CommunityMessage

with app.app_context():
    db.drop_all()
    db.create_all()

    # ---------- Users ----------
    owner = User(username='Krishna', email='owner@squadup.com', password=generate_password_hash('owner123'), is_owner=True)
    player = User(username='Rajveer', email='player@squadup.com', password=generate_password_hash('player123'), is_owner=False)
    others = [User(username=n, email=f'{n}@squadup.com', password=generate_password_hash('pass123'), is_owner=False)
              for n in ['om', 'jagdeep', 'rajveer', 'rohan', 'sneha']]
    db.session.add_all([owner, player] + others)
    db.session.commit()

    # ---------- Turfs (24 slots are created for each turf) ----------
    turfs = [
        ('tcxtennis', 'charholi', 700, 'Synthetic tennis court with floodlights.'),
        ('tcxfootball', 'alandi', 1000, '5-a-side football turf with changing rooms.'),
        ('swayam_football', 'pimpri', 600, '7-a-side football turf near the station.'),
        ('cricket', 'dighi', 1200, 'Box cricket ground with bowling machine.'),
    ]
    for name, loc, price, desc in turfs:
        t = Turf(name=name, location=loc, price_per_hour=price, description=desc, owner_id=owner.id)
        db.session.add(t)
        db.session.commit()
        create_slots_for_turf(t.id)

    # ---------- Communities ----------
    teams = [
        ('Champions FC', 'Football', 'Alandi', 11, others[0]),
        ('Team Avengers', 'Football', 'Pimpri', 12, others[1]),
        ('Thunder Strikers', 'Football', 'Dighi', 11, others[2]),
        ('Swift Falcons', 'Basketball', 'Moshi', 5, others[3]),
        ('Mighty Raiders', 'Cricket', 'Charholi', 12, others[4]),
        ('Team_1_Badminton', 'Badminton', 'Alandi', 4, others[0]),
        ('Team_5_tennis', 'Tennis', 'Charholi', 2, others[1]),
    ]
    for name, sport, loc, mx, creator in teams:
        c = Community(name=name, sport=sport, location=loc, max_players=mx, creator_id=creator.id,
                      description=f'{sport} group for regular weekend matches.')
        db.session.add(c)
        db.session.commit()
        db.session.add(CommunityMember(community_id=c.id, user_id=creator.id))
        db.session.add(CommunityMessage(community_id=c.id, user_id=creator.id,
                                        text=f'Welcome to {name}! Match this Sunday at 7 AM.'))
    db.session.commit()

    # Team_5_tennis is made full (2/2) so the "Full" case can be tested
    full_team = Community.query.filter_by(name='Team_5_tennis').first()
    db.session.add(CommunityMember(community_id=full_team.id, user_id=others[2].id))
    db.session.commit()

    # ---------- Sample booking requests (so the owner dashboard has data) ----------
    from datetime import date
    from models import Booking, Slot

    def make_booking(user, turf_name, slot_index, status):
        turf = Turf.query.filter_by(name=turf_name).first()
        slot = Slot.query.filter_by(turf_id=turf.id).order_by(Slot.id).all()[slot_index]
        booking = Booking(user_id=user.id, turf_id=turf.id, date=date.today(),
                          slot_time=slot.start_time, status=status)
        db.session.add(booking)
        db.session.flush()
        slot.is_booked = True
        slot.player_id = user.id
        slot.booking_id = booking.id

    make_booking(player, 'swayam_football', 18, 'Pending')
    make_booking(player, 'swayam_football', 19, 'Pending')
    make_booking(others[0], 'tcxfootball', 7, 'Pending')
    make_booking(player, 'cricket', 17, 'Approved')
    db.session.commit()

    print("Demo data created!")
    print("Owner login : owner@squadup.com  / owner123")
    print("Player login: player@squadup.com / player123")
