@echo off
rem Change to the directory where this script is located
cd /d "%~dp0"

echo Setting up Python virtual environment in %CD%...
python -m venv venv
call venv\Scripts\activate

echo Installing dependencies...
pip install -r requirements.txt

echo Setup complete!
echo To activate from project root: call stego_app\venv\Scripts\activate
