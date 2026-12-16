@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m cliente_py.cliente_app
) else (
    start "" pythonw -m cliente_py.cliente_app
)
