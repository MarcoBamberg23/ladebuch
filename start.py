#!/usr/bin/env python3
"""Startet die Ladebuch-Web-App lokal und öffnet sie im Browser."""

import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / '.venv'
ADRESSE = 'http://127.0.0.1:8000'


def venv_python() -> Path:
    if sys.platform == 'win32':
        return VENV / 'Scripts' / 'python.exe'
    return VENV / 'bin' / 'python'


def main():
    python = venv_python()
    if not python.exists():
        print('Erste Einrichtung: virtuelle Umgebung wird erstellt …')
        subprocess.run([sys.executable, '-m', 'venv', str(VENV)], check=True)
        subprocess.run(
            [str(python), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements.txt')],
            check=True,
        )

    threading.Timer(1.5, lambda: webbrowser.open(ADRESSE)).start()
    print(f'Ladebuch läuft unter {ADRESSE} – Beenden mit Strg+C.')
    try:
        subprocess.run(
            [str(python), '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'],
            cwd=ROOT,
        )
    except KeyboardInterrupt:
        print('\nLadebuch beendet.')


if __name__ == '__main__':
    main()
