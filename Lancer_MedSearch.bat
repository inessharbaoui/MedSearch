@echo off
cd /d "%~dp0"
python -c "import flask, spacy, fr_core_news_md" >nul 2>&1
if errorlevel 1 python -m pip install -r requirements.txt
python app.py
pause
