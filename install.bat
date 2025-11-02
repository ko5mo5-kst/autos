@echo off
chcp 65001 >nul
echo ========================================
echo Установка системы контроля качества прокрашивания
echo ========================================
echo.

echo [1/4] Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден!
    echo Пожалуйста, установите Python 3.10 или новее
    echo Скачать: https://www.python.org/downloads/
    pause
    exit /b 1
)

python --version
echo Python найден!
echo.

echo [2/4] Установка Python зависимостей...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить зависимости!
    pause
    exit /b 1
)
echo Зависимости установлены!
echo.

echo [3/4] Проверка Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo ВНИМАНИЕ: Node.js не найден!
    echo Frontend не будет установлен.
    echo Установите Node.js для работы frontend: https://nodejs.org/
    echo.
    goto :skip_frontend
)

node --version
echo Node.js найден!
echo.

echo [4/4] Установка Frontend зависимостей...
cd frontend
call npm install
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить frontend зависимости!
    cd ..
    pause
    exit /b 1
)
cd ..
echo Frontend зависимости установлены!
echo.

:skip_frontend
echo ========================================
echo Установка завершена успешно!
echo ========================================
echo.
echo Для запуска используйте: run.bat
echo.
pause

