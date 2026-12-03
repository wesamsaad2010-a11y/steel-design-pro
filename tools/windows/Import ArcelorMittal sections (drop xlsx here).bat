@echo off
rem Drag the ArcelorMittal section catalogue .xlsx file onto this file.
if "%~1"=="" (
  echo Drag the ArcelorMittal sections .xlsx file onto this .bat file.
  pause
  exit /b 1
)
"%~dp0server\sdp-server.exe" import-arcelormittal "%~1"
pause
