@echo off
chcp 65001 >nul
title Система контроля качества прокрашивания

echo ========================================
echo Запуск системы контроля качества
echo ========================================
echo.

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    echo Запустите install.bat для установки зависимостей
    pause
    exit /b 1
)

REM Проверка зависимостей
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Зависимости не установлены!
    echo Запустите install.bat для установки
    pause
    exit /b 1
)

REM Создание директорий
if not exist "uploads" mkdir uploads
if not exist "database" mkdir database

echo Запуск Backend сервера...
echo Backend будет доступен на: http://localhost:8000
echo API документация: http://localhost:8000/docs
echo.

start "Backend Server" cmd /k "python run.py"

REM Небольшая задержка для запуска backend
timeout /t 3 /nobreak >nul

REM Проверка Node.js для frontend
node --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ВНИМАНИЕ: Node.js не найден. Frontend не будет запущен.
    echo Backend доступен на http://localhost:8000
    echo API документация: http://localhost:8000/docs
    echo.
    echo Для работы frontend установите Node.js и запустите:
    echo   cd frontend
    echo   npm install
    echo   npm start
    pause
    exit /b 0
)

REM Проверка frontend зависимостей
if not exist "frontend\node_modules" (
    echo.
    echo Frontend зависимости не установлены. Устанавливаю...
    cd frontend
    call npm install
    if errorlevel 1 (
        echo ОШИБКА: Не удалось установить frontend зависимости!
        cd ..
        pause
        exit /b 1
    )
    cd ..
)

echo Запуск Frontend...
echo Frontend будет доступен на: http://localhost:3000
echo.
echo Окно можно закрыть - серверы продолжат работать в отдельных окнах
echo.

start "Frontend Server" cmd /k "cd frontend && npm start"

echo.
echo ========================================
echo Серверы запущены!
echo ========================================
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000 (откроется автоматически)
echo.
echo Для остановки закройте окна серверов
echo.
pause

