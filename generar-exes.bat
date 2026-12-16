@echo off
setlocal
cd /d "%~dp0"
call test-windows.bat build || goto error
set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m pip install pyinstaller || goto error

echo.
echo Generando BingoCliente.exe...
"%PYTHON%" -m PyInstaller --noconfirm BingoCliente.spec || goto error

echo.
echo Generando BingoServidor.exe...
"%PYTHON%" -m PyInstaller --noconfirm BingoServidor.spec || goto error
if not exist "dist\BingoCliente.exe" goto error
if not exist "dist\BingoServidor.exe" goto error

echo.
echo Listo! Los ejecutables estan en la carpeta dist\
pause
exit /b 0

:error
echo No se pudo completar la compilacion. Revisa el error anterior.
pause
exit /b 1
