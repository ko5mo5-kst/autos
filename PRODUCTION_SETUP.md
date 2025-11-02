# Инструкция по развертыванию на production сервере

## Сервер
- **IP адрес:** 31.56.240.171
- **Доступ:** http://31.56.240.171

## Быстрый запуск

### Вариант 1: Автоматическое развертывание (рекомендуется)

```bash
# На сервере выполните:
bash deploy_production.sh
```

Этот скрипт:
- Установит и настроит nginx
- Настроит systemd службу для backend
- Откроет необходимые порты в файерволе
- Настроит frontend для работы с IP адресом
- Запустит все службы

После выполнения проект будет доступен по адресу: **http://31.56.240.171**

### Вариант 2: Ручная настройка

#### 1. Настройка backend

Создайте файл `/etc/systemd/system/auto-backend.service`:

```ini
[Unit]
Description=Auto Quality Control Backend API
After=network.target

[Service]
Type=simple
User=your-username
Group=your-username
WorkingDirectory=/path/to/AUTO
Environment="PATH=/path/to/AUTO/venv/bin"
Environment="PYTHONUNBUFFERED=1"
ExecStart=/path/to/AUTO/venv/bin/python /path/to/AUTO/run_production.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Затем:
```bash
sudo systemctl daemon-reload
sudo systemctl enable auto-backend.service
sudo systemctl start auto-backend.service
```

#### 2. Настройка frontend

В файле `frontend/.env`:
```
REACT_APP_API_URL=http://31.56.240.171/api
```

Запуск:
```bash
cd frontend
npm start
```

Или для production сборки:
```bash
npm run build
```

#### 3. Настройка nginx

Создайте файл `/etc/nginx/sites-available/auto`:

```nginx
server {
    listen 80;
    server_name 31.56.240.171 localhost;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 50M;
    }

    # API документация
    location /docs {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
    }
}
```

Активируйте:
```bash
sudo ln -s /etc/nginx/sites-available/auto /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
```

#### 4. Настройка файервола

```bash
sudo ufw allow 80/tcp
sudo ufw allow 22/tcp
sudo ufw enable
```

## Проверка работы

1. **Проверьте backend:**
   ```bash
   curl http://localhost:8000/api/stats
   ```

2. **Проверьте nginx:**
   ```bash
   sudo systemctl status nginx
   ```

3. **Проверьте backend службу:**
   ```bash
   sudo systemctl status auto-backend.service
   ```

4. **Откройте в браузере:**
   ```
   http://31.56.240.171
   ```

## Управление службами

### Backend

```bash
# Статус
sudo systemctl status auto-backend.service

# Запуск
sudo systemctl start auto-backend.service

# Остановка
sudo systemctl stop auto-backend.service

# Перезапуск
sudo systemctl restart auto-backend.service

# Просмотр логов
sudo journalctl -u auto-backend.service -f
```

### Nginx

```bash
# Статус
sudo systemctl status nginx

# Перезапуск
sudo systemctl restart nginx

# Проверка конфигурации
sudo nginx -t
```

### Frontend (если запускается отдельно)

Для production рекомендуется использовать PM2:

```bash
# Установка PM2
sudo npm install -g pm2

# Запуск
cd frontend
pm2 start npm --name "auto-frontend" -- start
pm2 save
pm2 startup
```

## Обновление проекта

После обновления кода:

```bash
# Обновляем зависимости (если нужно)
source venv/bin/activate
pip install -r requirements.txt

cd frontend
npm install
cd ..

# Выполняем миграции (если нужно)
python migrate_db.py

# Перезапускаем службы
sudo systemctl restart auto-backend.service
cd frontend
pm2 restart auto-frontend
```

## Решение проблем

### Backend не запускается

```bash
# Проверьте логи
sudo journalctl -u auto-backend.service -n 50

# Проверьте что порт свободен
sudo lsof -i :8000

# Проверьте виртуальное окружение
source venv/bin/activate
which python
python --version
```

### Frontend не подключается к backend

1. Проверьте `.env` файл в `frontend/`:
   ```bash
   cat frontend/.env
   ```
   Должно быть: `REACT_APP_API_URL=http://31.56.240.171/api`

2. Перезапустите frontend после изменения `.env`

3. Проверьте что backend доступен:
   ```bash
   curl http://31.56.240.171/api/stats
   ```

### Nginx возвращает 502 Bad Gateway

1. Проверьте что backend запущен:
   ```bash
   sudo systemctl status auto-backend.service
   ```

2. Проверьте логи nginx:
   ```bash
   sudo tail -f /var/log/nginx/error.log
   ```

3. Проверьте доступность backend:
   ```bash
   curl http://localhost:8000/api/stats
   ```

### Проблемы с загрузкой файлов

Убедитесь что в nginx конфиге есть:
```nginx
client_max_body_size 50M;
```

И перезапустите nginx:
```bash
sudo systemctl restart nginx
```

## Настройка SSL (HTTPS) - опционально

Для production рекомендуется использовать HTTPS. Можно использовать Let's Encrypt:

```bash
sudo apt-get install certbot python3-certbot-nginx -y
sudo certbot --nginx -d 31.56.240.171
```

## Доступ к проекту

После развертывания проект будет доступен:
- **Frontend:** http://31.56.240.171
- **Backend API:** http://31.56.240.171/api
- **API документация:** http://31.56.240.171/docs

