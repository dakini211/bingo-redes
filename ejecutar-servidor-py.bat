@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m servidor_py.servidor_app
) else (
    start "" pythonw -m servidor_py.servidor_app
)
