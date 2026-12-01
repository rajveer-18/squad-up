@echo off
REM ---- Squad Up: run the Selenium automation tests (Community module) ----
REM Keep the website running in another window (python app.py) before you start.
cd /d "%~dp0.."
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else if exist ..\venv\Scripts\activate.bat (
    call ..\venv\Scripts\activate.bat
)
pip install -r requirements.txt -r requirements-dev.txt
python -c "import pytest_html" 2>nul
if errorlevel 1 (
    echo pytest-html not installed - running without the HTML report
    pytest automation -v
) else (
    pytest automation -v --html=automation\report.html --self-contained-html
    echo HTML report: automation\report.html
    start "" "automation\report.html"
)
echo.
echo Screenshots are saved in automation\screenshots
pause
