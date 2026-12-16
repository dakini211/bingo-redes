@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv || goto error
    ) else (
        py -3 -m venv .venv || goto error
    )
)
"%PYTHON%" -m pip install -r requirements.txt pyinstaller || goto error

for %%P in (BingoCliente BingoServidor) do (
    echo Generando %%P.exe...
    "%PYTHON%" -m PyInstaller --noconfirm %%P.spec || goto error
    if not exist "dist\%%P.exe" goto error
)

echo.
echo Listo! Los ejecutables estan en la carpeta dist\
pause
exit /b 0

:error
echo No se pudo completar la compilacion. Revisa el error anterior.
pause
exit /b 1
