@echo off
cd /d "%~dp0"
start "Dashboard Server" cmd /k py -m streamlit run dashboard.py --server.headless true
timeout /t 8 /nobreak >nul
start msedge --app=http://localhost:8501
