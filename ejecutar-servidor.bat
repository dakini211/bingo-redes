@echo off
setlocal
set "JAVAW=javaw"
for /d %%D in ("C:\Program Files\Eclipse Adoptium\jdk-21*") do (
    if exist "%%D\bin\javaw.exe" set "JAVAW=%%D\bin\javaw.exe"
)
start "" "%JAVAW%" -jar "%~dp0servidor\target\bingo-servidor.jar"
