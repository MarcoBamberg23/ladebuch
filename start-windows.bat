@echo off
rem Ladebuch per Doppelklick starten (Windows).
rem Voraussetzung: Python 3 ist installiert (https://www.python.org/downloads/).
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 start.py
) else (
    python start.py
)

if errorlevel 1 (
    echo.
    echo Die Anwendung wurde mit einem Fehler beendet.
    echo Pruefen Sie, ob Python 3 installiert ist: https://www.python.org/downloads/
) else (
    echo.
    echo Ladebuch wurde beendet.
)
echo.
pause
