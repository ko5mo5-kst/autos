# Инструкция по запуску проекта на Ubuntu 16.04

## Системные требования

- Ubuntu 16.04 или выше
- Python 3.10+ (или 3.8+ для Ubuntu 16.04)
- Node.js 18+ (или 14+ для Ubuntu 16.04)
- pip3 и npm

## Шаг 1: Обновление системы

```bash
sudo apt-get update
sudo apt-get upgrade -y
```

## Шаг 2: Установка Python 3.10+

Ubuntu 16.04 по умолчанию имеет Python 3.5, но нам нужен Python 3.10+. 

### Вариант 1: Использование deadsnakes PPA (рекомендуется)

```bash
# Добавляем репозиторий
sudo apt-get install software-properties-common -y
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt-get update

# Устанавливаем Python 3.10
sudo apt-get install python3.10 python3.10-venv python3.10-dev -y

# Устанавливаем дополнительные зависимости
sudo apt-get install build-essential libssl-dev libffi-dev python3-pip -y

# Проверяем версию
python3.10 --version
```

### Вариант 2: Компиляция из исходников (если PPA не работает)

```bash
# Устанавливаем зависимости для компиляции
sudo apt-get install build-essential zlib1g-dev libncurses5-dev libgdbm-dev libnss3-dev libssl-dev libreadline-dev libffi-dev libsqlite3-dev wget libbz2-dev -y

# Скачиваем и компилируем Python 3.10
cd /tmp
wget https://www.python.org/ftp/python/3.10.12/Python-3.10.12.tgz
tar -xzf Python-3.10.12.tgz
cd Python-3.10.12
./configure --enable-optimizations
make -j$(nproc)
sudo make altinstall

# Проверяем версию
python3.10 --version
```

## Шаг 3: Установка Node.js и npm

Ubuntu 16.04 имеет старую версию Node.js, поэтому установим новую версию через NodeSource:

```bash
# Устанавливаем Node.js 18.x LTS
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# Или для Node.js 14.x (если 18 не поддерживается):
# curl -fsSL https://deb.nodesource.com/setup_14.x | sudo -E bash -
# sudo apt-get install -y nodejs

# Проверяем версии
node --version
npm --version
```

Альтернативно, можно использовать nvm:

```bash
# Устанавливаем nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash

# Перезагружаем терминал или выполняем:
source ~/.bashrc

# Устанавливаем Node.js 18
nvm install 18
nvm use 18
nvm alias default 18

# Проверяем версию
node --version
```

## Шаг 4: Клонирование/копирование проекта

Если проект уже скопирован на сервер, переходите к следующему шагу.

Или используйте git:

```bash
# Устанавливаем git
sudo apt-get install git -y

# Клонируем проект (если есть репозиторий)
# git clone <your-repo-url>
# cd AUTO
```

## Шаг 5: Установка зависимостей Python

```bash
cd /path/to/AUTO

# Создаем виртуальное окружение с Python 3.10
python3.10 -m venv venv

# Активируем виртуальное окружение
source venv/bin/activate

# Обновляем pip
pip install --upgrade pip setuptools wheel

# Устанавливаем зависимости
pip install -r requirements.txt
```

## Шаг 6: Установка зависимостей Frontend

```bash
cd frontend

# Устанавливаем зависимости
npm install

# Возвращаемся в корневую директорию
cd ..
```

## Шаг 7: Настройка базы данных

```bash
# Активируем виртуальное окружение (если еще не активировано)
source venv/bin/activate

# Выполняем миграцию базы данных
python migrate_db.py
```

## Шаг 8: Запуск проекта

### Вариант 1: Запуск в терминале (для разработки)

Откройте два терминала:

**Терминал 1 - Backend:**
```bash
cd /path/to/AUTO
source venv/bin/activate
python run.py
# Или: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Терминал 2 - Frontend:**
```bash
cd /path/to/AUTO/frontend
npm start
```

### Вариант 2: Использование systemd служб (для production)

Создайте службу для backend:

```bash
sudo nano /etc/systemd/system/auto-backend.service
```

Содержимое файла:
```ini
[Unit]
Description=Auto Quality Control Backend
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/AUTO
Environment="PATH=/path/to/AUTO/venv/bin"
ExecStart=/path/to/AUTO/venv/bin/python /path/to/AUTO/run.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Активируем службу:
```bash
# Заменяем путь и пользователя
sudo sed -i 's|/path/to/AUTO|'$(pwd)'|g' /etc/systemd/system/auto-backend.service
sudo sed -i 's|your-username|'$(whoami)'|g' /etc/systemd/system/auto-backend.service

# Перезагружаем systemd
sudo systemctl daemon-reload

# Запускаем службу
sudo systemctl enable auto-backend.service
sudo systemctl start auto-backend.service

# Проверяем статус
sudo systemctl status auto-backend.service
```

Для frontend можно использовать PM2 или nginx:

**С PM2:**
```bash
# Устанавливаем PM2
sudo npm install -g pm2

# Запускаем frontend через PM2
cd /path/to/AUTO/frontend
pm2 start npm --name "auto-frontend" -- start
pm2 save
pm2 startup
```

**С Nginx (рекомендуется для production):**
```bash
# Устанавливаем nginx
sudo apt-get install nginx -y

# Настраиваем nginx для проксирования
sudo nano /etc/nginx/sites-available/auto
```

Содержимое конфига nginx:
```nginx
server {
    listen 80;
    server_name your-domain.com;  # или IP адрес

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
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Backend документация
    location /docs {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Активируем конфиг:
```bash
sudo ln -s /etc/nginx/sites-available/auto /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## Шаг 9: Настройка файервола (опционально)

```bash
# Проверяем статус UFW
sudo ufw status

# Разрешаем порты (если используем напрямую, без nginx)
sudo ufw allow 8000/tcp  # Backend
sudo ufw allow 3000/tcp  # Frontend
sudo ufw allow 80/tcp    # HTTP (если используем nginx)
sudo ufw allow 443/tcp   # HTTPS (если используем SSL)

# Или просто включим UFW с базовыми настройками
sudo ufw enable
```

## Проверка работы

После запуска проверьте:

1. **Backend API:**
   ```bash
   curl http://localhost:8000/api/stats
   ```

2. **Frontend:**
   Откройте в браузере: `http://your-server-ip:3000` или `http://localhost:3000`

3. **Документация API:**
   Откройте в браузере: `http://localhost:8000/docs`

## Возможные проблемы и решения

### Проблема 1: Ошибка "ModuleNotFoundError: No module named 'cv2'"

Решение:
```bash
# Устанавливаем системные зависимости для OpenCV
sudo apt-get install libopencv-dev python3-opencv -y

# Переустанавливаем opencv-python
source venv/bin/activate
pip uninstall opencv-python -y
pip install opencv-python
```

### Проблема 2: Ошибка при установке зависимостей Node.js

Решение:
```bash
# Очищаем кэш npm
npm cache clean --force

# Удаляем node_modules и package-lock.json
rm -rf node_modules package-lock.json

# Устанавливаем заново
npm install
```

### Проблема 3: Порт уже занят

Решение:
```bash
# Проверяем что использует порт
sudo lsof -i :8000  # для backend
sudo lsof -i :3000  # для frontend

# Убиваем процесс или меняем порт в настройках
```

### Проблема 4: Ошибки с правами доступа

Решение:
```bash
# Проверяем права на директории
sudo chown -R $USER:$USER /path/to/AUTO

# Даем права на выполнение скриптам
chmod +x run.py
```

### Проблема 5: Python 3.10 не найден

Решение:
```bash
# Создаем символическую ссылку
sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.10 1

# Проверяем
python3 --version
```

## Альтернативный способ: Использование Docker

Если возникают проблемы с установкой зависимостей, можно использовать Docker:

```bash
# Устанавливаем Docker
sudo apt-get install docker.io docker-compose -y
sudo systemctl start docker
sudo systemctl enable docker

# Добавляем пользователя в группу docker
sudo usermod -aG docker $USER
# Выйдите и войдите снова

# Запускаем через docker-compose
cd /path/to/AUTO
docker-compose up -d

# Проверяем статус
docker-compose ps
```

## Полезные команды

```bash
# Просмотр логов backend (если используется systemd)
sudo journalctl -u auto-backend.service -f

# Просмотр логов frontend (если используется PM2)
pm2 logs auto-frontend

# Перезапуск backend
sudo systemctl restart auto-backend.service

# Остановка всех служб
sudo systemctl stop auto-backend.service
pm2 stop auto-frontend
```

## Дополнительная информация

- В Ubuntu 16.04 может потребоваться дополнительная настройка для работы с современными библиотеками
- Рекомендуется обновить систему до Ubuntu 18.04+ для лучшей совместимости
- Для production рекомендуется использовать nginx в качестве reverse proxy
- Всегда создавайте резервные копии базы данных перед обновлениями

