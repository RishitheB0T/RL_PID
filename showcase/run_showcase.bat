@echo off
rem Starts a small local web server for the showcase and opens it in the browser.
cd /d "%~dp0"
start "" http://localhost:8000
python -m http.server 8000
