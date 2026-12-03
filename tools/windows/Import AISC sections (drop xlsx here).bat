@echo off
rem Drag the AISC Shapes Database v16.0 .xlsx file onto this file.
if "%~1"=="" (
  echo Drag the AISC Shapes Database v16.0 .xlsx file onto this .bat file.
  pause
  exit /b 1
)
"%~dp0server\sdp-server.exe" import-aisc "%~1"
pause
