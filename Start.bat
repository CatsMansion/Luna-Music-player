@echo off
cd /d "%~dp0"
python luna.py
if errorlevel 1 pause
