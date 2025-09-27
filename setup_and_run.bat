@echo off
echo ============================================
echo NairaDB Setup and Run Script
echo ============================================
echo.

echo Activating virtual environment...
call venv\Scripts\activate

echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Running NGX Data Fetcher (Phase 1)...
python fetch_ngx_data.py

echo.
echo Running Data Validation...
python validate_data.py

echo.
echo ============================================
echo Process completed!
echo ============================================
pause