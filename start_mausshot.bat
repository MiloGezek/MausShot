@echo off
rem MausShot ohne Konsolenfenster starten (pythonw = kein Fenster)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0mausshot.py"
