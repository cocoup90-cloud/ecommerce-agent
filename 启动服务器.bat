@echo off
chcp 65001 >nul
echo 启动电商经营助手...
echo.
cd /d "%~dp0"
python app.py
pause
