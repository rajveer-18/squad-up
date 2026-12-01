# Squad Up – Sports Turf Booking & Community Platform

A full-stack web application where players find and book sports turfs, and form sports communities with group chat. Turf owners list their turfs, manage time slots, and approve or reject booking requests.

Second Year Minor Project, School of Computer Engineering, MIT Academy of Engineering, Alandi (D), Pune.

![Join a community](docs/screenshots/join-community.png)

## Features

**Players**
- Search and browse turfs, book one-hour slots, and get a booking confirmation
- Booking requests go to the turf owner for approval; players are notified of the result
- Booking history with total spend, and cancellation of pending requests
- Create, search, join and leave sports communities (with a player limit per team)
- Community group chat, favourite turfs, notifications, Help & Support

**Turf owners**
- Dashboard with stats (turfs, pending requests, approved bookings, earnings)
- Add turfs (24 one-hour slots are created automatically), block / unblock slots
- Approve or reject booking requests (with an optional reason), filter requests by status

**Security**
- Passwords are stored as salted hashes (Werkzeug `scrypt`), never as plain text
- Role-based access: player pages and owner pages are protected separately
- Secret key read from the `SECRET_KEY` environment variable

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Flask |
| Database | SQLite with Flask-SQLAlchemy (9 models) |
| Frontend | Jinja2 templates, HTML, CSS, JavaScript |
| Testing | Selenium WebDriver + pytest + pytest-html, JUnit 5 + JaCoCo |

## Testing

**Automated UI testing (Selenium + pytest):** 12 end-to-end test cases (CM-01 to CM-12) for the Community module – create, validation (blank name, player limit, duplicate name), search, join, full team, group chat, empty message, non-member access, leave, and creator-cannot-leave. Each run produces an HTML report with a screenshot per test.

**Unit testing with code coverage (JUnit 5 + JaCoCo):** 18 unit tests for the booking and community business rules (implemented as a Java module), reaching **100% instruction and 100% branch coverage**.

| Search communities | Group chat |
|---|---|
| ![Search](docs/screenshots/search-communities.png) | ![Group chat](docs/screenshots/group-chat.png) |

*Screenshots captured automatically during the Selenium test run.*

## How to Run

**Windows (easiest):** double-click `run.bat`. It creates a virtual environment, installs the packages, adds demo data the first time, and starts the website.

**Manual (Windows / Linux / Mac):**

```
python -m venv venv
venv\Scripts\activate            (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python seed.py                   (creates demo data; run again to reset)
python app.py
```

Then open **http://127.0.0.1:5000**.

Optional environment variables: `SECRET_KEY` (session secret) and `FLASK_DEBUG=1` (debug mode).

### Demo accounts (created by `seed.py`)

| Role | Email | Password |
|------|-------|----------|
| Owner | owner@squadup.com | owner123 |
| Player | player@squadup.com | player123 |

### Running the tests

- **Selenium:** start the app (`python app.py`), then run `automation\run_automation.bat` in a second window. Needs Google Chrome. The HTML report opens automatically.
- **JUnit + JaCoCo:** run `junit_jacoco\run_tests.bat`. Needs a JDK; JUnit and JaCoCo are downloaded automatically. The coverage report opens automatically.

## Project Structure

```
app.py                 Flask routes
models.py              Database models (User, Turf, Slot, Booking, Community, ...)
seed.py                Demo data
templates/             HTML pages (Jinja2)
static/                CSS, JavaScript, images
automation/            Selenium + pytest UI tests
junit_jacoco/          JUnit 5 tests and JaCoCo coverage for the business rules
docs/screenshots/      Screenshots used in this README
```

## Future Improvements

- Date-wise slot booking (currently slots are booked for the current day)
- Location-based turf and player discovery
- REST API for a mobile client
- Deployment with a production database

## Team

- Rajveer Patil
- Krishna Rajput
