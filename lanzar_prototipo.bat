@echo off
REM Prototipo demostrativo (paso 5.2). Herramienta de investigacion. No emite diagnosticos.
cd /d "%~dp0"
set PYTHONPATH=
".venv\Scripts\python.exe" -m src.prototipo.app
pause
