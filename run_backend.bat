@echo off
chcp 65001 >nul
title Backend - Система контроля качества

echo Запуск Backend сервера...
echo.

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    pause
    exit /b 1
)

REM Создание директорий
if not exist "uploads" mkdir uploads
if not exist "database" mkdir database

echo Backend доступен на: http://localhost:8000
echo API документация: http://localhost:8000/docs
echo.
echo Для остановки нажмите Ctrl+C
echo.

python run.py

pause

