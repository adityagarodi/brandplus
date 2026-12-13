@echo off
title BRANDPULSE - Social Media Sentiment Analysis
cls
echo =====================================================================
echo   BRANDPULSE: Sentiment Analysis of Social Media Data
echo   Domain: Natural Language Processing (NLP) ^& Text Analytics
echo =====================================================================
echo.
echo [*] Checking dependencies...
python -c "import flask, nltk, pandas" 2>nul
if %errorlevel% neq 0 (
    echo [!] Missing dependencies detected. Installing from requirements.txt...
    pip install -r requirements.txt
)

echo [*] Starting BRANDPULSE Flask Server...
echo [*] Open your web browser at: http://127.0.0.1:5000
echo =====================================================================
python app.py
pause

