@echo off
chcp 65001 > nul
title RideRadar - Сервер и радар для самоката
echo ========================================================
echo   RideRadar - Локальный гео-сервер и радар
echo ========================================================
echo.
echo [1/2] Запуск браузера...
start http://localhost:8000
echo.
echo [2/2] Запуск FastAPI сервера (Uvicorn)...
echo Документация API: http://localhost:8000/docs
echo.
python -m uvicorn backend.server:app --port 8000 --host 0.0.0.0 --reload
pause

