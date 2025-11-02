#!/bin/bash

# Скрипт для быстрого запуска в production режиме

SERVER_IP="31.56.240.171"
PROJECT_DIR=$(cd "$(dirname "$0")" && pwd)

echo "Запуск проекта в production режиме..."
echo "IP: $SERVER_IP"
echo ""

# Активируем виртуальное окружение
if [ ! -d "venv" ]; then
    echo "Ошибка: виртуальное окружение не найдено. Запустите install_ubuntu.sh"
    exit 1
fi

source venv/bin/activate

# Обновляем .env для frontend
cd frontend
if [ ! -f ".env" ]; then
    echo "REACT_APP_API_URL=http://$SERVER_IP/api" > .env
else
    if ! grep -q "REACT_APP_API_URL" .env; then
        echo "REACT_APP_API_URL=http://$SERVER_IP/api" >> .env
    else
        sed -i "s|REACT_APP_API_URL=.*|REACT_APP_API_URL=http://$SERVER_IP/api|g" .env
    fi
fi
cd ..

# Запускаем backend в фоне
echo "Запуск backend..."
python run_production.py > backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend запущен (PID: $BACKEND_PID)"

# Небольшая задержка для запуска backend
sleep 2

# Запускаем frontend
echo "Запуск frontend..."
cd frontend
npm start > ../frontend.log 2>&1 &
FRONTEND_PID=$!
echo "Frontend запущен (PID: $FRONTEND_PID)"
cd ..

echo ""
echo "Проект запущен!"
echo "Backend PID: $BACKEND_PID"
echo "Frontend PID: $FRONTEND_PID"
echo ""
echo "Доступ по адресу: http://$SERVER_IP"
echo ""
echo "Логи:"
echo "  Backend:  tail -f backend.log"
echo "  Frontend: tail -f frontend.log"
echo ""
echo "Для остановки:"
echo "  kill $BACKEND_PID $FRONTEND_PID"
echo ""

