@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 orb_gui.py) else (python orb_gui.py)
if errorlevel 1 pause
