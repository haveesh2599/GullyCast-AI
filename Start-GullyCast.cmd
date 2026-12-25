@echo off
cd /d "%~dp0"
python -c "import flask, requests" 2>nul
if errorlevel 1 (
  echo Install the requirements first with python -m pip install -r requirements.txt
  pause
  exit /b 1
)
echo Open http://127.0.0.1:5086 in your browser once the server starts.
echo Press Enter to skip the key and use keypad and text mode.
python app.py --voice
pause
