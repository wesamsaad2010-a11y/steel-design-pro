@echo off
rem Starts the engine server (minimised window) and then the app.
cd /d "%~dp0"
start "Steel Design Pro server" /min "%~dp0server\sdp-server.exe"
rem Give the server a few seconds to start.
timeout /t 4 /nobreak >nul
start "" "%~dp0app\steel_design_pro.exe"
