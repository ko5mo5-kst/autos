#!/bin/bash

# Скрипт автоматической установки для Ubuntu 16.04+
# Использование: bash install_ubuntu.sh

set -e  # Остановка при ошибке

echo "=========================================="
echo "Установка системы контроля качества"
echo "=========================================="
echo ""

# Проверка системы
echo "[1/8] Проверка системы..."
if [ -f /etc/os-release ]; then
    . /etc/os-release
    echo "Обнаружена ОС: $PRETTY_NAME"
else
    echo "Не удалось определить ОС. Продолжаем..."
fi

# Обновление системы
echo ""
echo "[2/8] Обновление системы..."
sudo apt-get update -y
sudo apt-get upgrade -y

# Установка базовых зависимостей
echo ""
echo "[3/8] Установка базовых зависимостей..."
sudo apt-get install -y \
    software-properties-common \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-pip \
    curl \
    wget \
    git

# Установка Python 3.10
echo ""
echo "[4/8] Установка Python 3.10..."
if ! command -v python3.10 &> /dev/null; then
    sudo add-apt-repository ppa:deadsnakes/ppa -y
    sudo apt-get update -y
    sudo apt-get install -y python3.10 python3.10-venv python3.10-dev
    echo "✓ Python 3.10 установлен"
else
    echo "✓ Python 3.10 уже установлен"
fi

# Установка Node.js
echo ""
echo "[5/8] Установка Node.js..."
if ! command -v node &> /dev/null; then
    # Пытаемся установить через NodeSource
    curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
    sudo apt-get install -y nodejs
    echo "✓ Node.js установлен"
else
    NODE_VERSION=$(node --version)
    echo "✓ Node.js уже установлен: $NODE_VERSION"
fi

# Проверка версий
echo ""
echo "[6/8] Проверка версий..."
PYTHON_VERSION=$(python3.10 --version 2>&1 || echo "не найден")
NODE_VERSION=$(node --version 2>&1 || echo "не найден")
NPM_VERSION=$(npm --version 2>&1 || echo "не найден")

echo "Python: $PYTHON_VERSION"
echo "Node.js: $NODE_VERSION"
echo "npm: $NPM_VERSION"

# Создание виртуального окружения
echo ""
echo "[7/8] Настройка Python окружения..."
if [ ! -d "venv" ]; then
    python3.10 -m venv venv
    echo "✓ Виртуальное окружение создано"
else
    echo "✓ Виртуальное окружение уже существует"
fi

source venv/bin/activate
pip install --upgrade pip setuptools wheel

# Установка зависимостей Python
echo ""
echo "[8/8] Установка зависимостей..."

echo "Устанавливаем Python зависимости..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "✓ Python зависимости установлены"
else
    echo "⚠ requirements.txt не найден"
fi

# Установка зависимостей Node.js
echo ""
echo "Устанавливаем Node.js зависимости..."
if [ -d "frontend" ]; then
    cd frontend
    if [ -f "package.json" ]; then
        npm install
        echo "✓ Node.js зависимости установлены"
    else
        echo "⚠ package.json не найден"
    fi
    cd ..
else
    echo "⚠ Директория frontend не найдена"
fi

# Миграция базы данных
echo ""
echo "Выполняем миграцию базы данных..."
if [ -f "migrate_db.py" ]; then
    python migrate_db.py
    echo "✓ Миграция базы данных выполнена"
else
    echo "⚠ migrate_db.py не найден"
fi

echo ""
echo "=========================================="
echo "Установка завершена!"
echo "=========================================="
echo ""
echo "Для запуска проекта:"
echo ""
echo "1. Backend (в одном терминале):"
echo "   source venv/bin/activate"
echo "   python run.py"
echo ""
echo "2. Frontend (в другом терминале):"
echo "   cd frontend"
echo "   npm start"
echo ""
echo "Или используйте docker-compose:"
echo "   docker-compose up -d"
echo ""

