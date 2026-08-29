@echo off
rem Change to script directory
cd /d "%~dp0"
echo Starting Steganography App...
call venv\Scripts\activate
streamlit run app.py
