@echo off
chcp 65001 >nul
title Frontend - Система контроля качества

echo Запуск Frontend сервера...
echo.

REM Проверка Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Node.js не найден!
    echo Установите Node.js: https://nodejs.org/
    pause
    exit /b 1
)

REM Проверка зависимостей
if not exist "node_modules" (
    echo Установка зависимостей...
    call npm install
    if errorlevel 1 (
        echo ОШИБКА: Не удалось установить зависимости!
        pause
        exit /b 1
    )
)

echo Frontend будет доступен на: http://localhost:3000
echo.
echo Для остановки нажмите Ctrl+C
echo.

npm start

pause

