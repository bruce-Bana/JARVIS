@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 jarvis_multi.py) else (python jarvis_multi.py)
if errorlevel 1 pause
