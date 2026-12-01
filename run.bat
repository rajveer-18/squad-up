@echo off
REM ---- Squad Up: first-time setup and run (Windows) ----
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)
call venv\Scripts\activate
pip install -r requirements.txt
if not exist instance\turf_booking.db (
    echo Creating demo data...
    python seed.py
)
echo.
echo Open http://127.0.0.1:5000 in your browser
python app.py
pause
