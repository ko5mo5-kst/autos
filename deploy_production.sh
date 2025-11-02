#!/bin/bash

# Скрипт для развертывания проекта на production сервере
# IP сервера: 31.56.240.171
# Использование: bash deploy_production.sh

set -e

SERVER_IP="31.56.240.171"
PROJECT_DIR=$(pwd)

echo "=========================================="
echo "Развертывание проекта на production"
echo "IP сервера: $SERVER_IP"
echo "=========================================="
echo ""

# Проверка, что мы в корневой директории проекта
if [ ! -f "main.py" ]; then
    echo "Ошибка: main.py не найден. Запустите скрипт из корневой директории проекта."
    exit 1
fi

# 1. Установка nginx
echo "[1/6] Установка nginx..."
if ! command -v nginx &> /dev/null; then
    sudo apt-get update -y
    sudo apt-get install nginx -y
    echo "✓ Nginx установлен"
else
    echo "✓ Nginx уже установлен"
fi

# 2. Настройка конфигурации nginx
echo ""
echo "[2/6] Настройка nginx..."
sudo tee /etc/nginx/sites-available/auto > /dev/null <<EOF
server {
    listen 80;
    server_name $SERVER_IP localhost;

    # Frontend - статические файлы после сборки
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # Таймауты для больших файлов
        proxy_connect_timeout 600;
        proxy_send_timeout 600;
        proxy_read_timeout 600;
        send_timeout 600;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # Увеличиваем размер загружаемых файлов
        client_max_body_size 50M;
        
        # Таймауты
        proxy_connect_timeout 600;
        proxy_send_timeout 600;
        proxy_read_timeout 600;
        send_timeout 600;
    }

    # Backend документация API
    location /docs {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }

    # Backend OpenAPI схема
    location /openapi.json {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
    }

    # Статические файлы для загруженных изображений (опционально)
    location /uploads {
        alias $PROJECT_DIR/uploads;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Активируем конфигурацию
sudo ln -sf /etc/nginx/sites-available/auto /etc/nginx/sites-enabled/

# Удаляем дефолтную конфигурацию
sudo rm -f /etc/nginx/sites-enabled/default

# Проверяем конфигурацию
echo ""
echo "Проверка конфигурации nginx..."
sudo nginx -t

if [ $? -eq 0 ]; then
    echo "✓ Конфигурация nginx корректна"
    sudo systemctl restart nginx
    sudo systemctl enable nginx
    echo "✓ Nginx перезапущен и включен в автозагрузку"
else
    echo "⚠ Ошибка в конфигурации nginx"
    exit 1
fi

# 3. Настройка systemd службы для backend
echo ""
echo "[3/6] Настройка systemd службы для backend..."
USER_NAME=$(whoami)
PROJECT_DIR_ABS=$(cd "$PROJECT_DIR" && pwd)

sudo tee /etc/systemd/system/auto-backend.service > /dev/null <<EOF
[Unit]
Description=Auto Quality Control Backend API
After=network.target

[Service]
Type=simple
User=$USER_NAME
Group=$USER_NAME
WorkingDirectory=$PROJECT_DIR_ABS
Environment="PATH=$PROJECT_DIR_ABS/venv/bin"
Environment="PYTHONUNBUFFERED=1"
ExecStart=$PROJECT_DIR_ABS/venv/bin/python $PROJECT_DIR_ABS/run.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Перезагружаем systemd
sudo systemctl daemon-reload
sudo systemctl enable auto-backend.service
echo "✓ Служба backend настроена"

# 4. Настройка переменных окружения для frontend
echo ""
echo "[4/6] Настройка frontend..."
cd frontend

# Обновляем .env файл для production
if [ -f ".env" ]; then
    sed -i "s|REACT_APP_API_URL=.*|REACT_APP_API_URL=http://$SERVER_IP/api|g" .env
else
    echo "REACT_APP_API_URL=http://$SERVER_IP/api" > .env
fi
echo "✓ .env настроен для IP: $SERVER_IP"

cd ..

# 5. Настройка файервола
echo ""
echo "[5/6] Настройка файервола..."
if command -v ufw &> /dev/null; then
    sudo ufw allow 80/tcp comment 'HTTP'
    sudo ufw allow 22/tcp comment 'SSH'
    echo "✓ Порты 80 и 22 открыты"
else
    echo "⚠ UFW не установлен, пропускаем настройку файервола"
fi

# 6. Запуск служб
echo ""
echo "[6/6] Запуск служб..."
sudo systemctl start auto-backend.service

# Проверка статуса
if sudo systemctl is-active --quiet auto-backend.service; then
    echo "✓ Backend служба запущена"
else
    echo "⚠ Backend служба не запустилась, проверьте логи: sudo journalctl -u auto-backend.service -f"
fi

echo ""
echo "=========================================="
echo "Развертывание завершено!"
echo "=========================================="
echo ""
echo "Проект должен быть доступен по адресу:"
echo "  http://$SERVER_IP"
echo ""
echo "Полезные команды:"
echo "  Просмотр логов backend:  sudo journalctl -u auto-backend.service -f"
echo "  Перезапуск backend:      sudo systemctl restart auto-backend.service"
echo "  Статус backend:          sudo systemctl status auto-backend.service"
echo "  Перезапуск nginx:        sudo systemctl restart nginx"
echo "  Статус nginx:            sudo systemctl status nginx"
echo ""
echo "Для запуска frontend в production режиме:"
echo "  cd frontend"
echo "  npm start"
echo ""
echo "Или для production сборки:"
echo "  cd frontend"
echo "  npm run build"
echo "  # Затем настройте nginx для отдачи статических файлов"
echo ""

