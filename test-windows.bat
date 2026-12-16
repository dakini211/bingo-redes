@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto error
)

set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m pip install -r requirements.txt || goto error
"%PYTHON%" -c "import tkinter, customtkinter, cryptography" || goto error
"%PYTHON%" -m unittest discover -s servidor_py -v || goto error
echo Todas las pruebas pasaron.
if "%~1"=="" pause
exit /b 0

:error
echo No se pudo completar la prueba. Revisa el error anterior.
if "%~1"=="" pause
exit /b 1
