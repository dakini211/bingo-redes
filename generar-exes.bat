@echo off
echo Instalando/verificando PyInstaller y dependencias...
python -m pip install -r requirements.txt pyinstaller

echo.
echo Generando BingoCliente.exe...
python -m PyInstaller --noconfirm --onefile --windowed --name BingoCliente --collect-all customtkinter --paths . cliente_py/cliente_app.py

echo.
echo Generando BingoServidor.exe...
python -m PyInstaller --noconfirm --onefile --windowed --name BingoServidor --collect-all customtkinter --paths . servidor_py/servidor_app.py

echo.
echo Listo! Los ejecutables estan en la carpeta dist\
pause
