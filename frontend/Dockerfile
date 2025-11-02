FROM node:18-alpine

WORKDIR /app

# Копирование package.json
COPY package*.json ./

# Установка зависимостей
RUN npm install

# Копирование приложения
COPY . .

# Порт для React
EXPOSE 3000

# Запуск приложения
CMD ["npm", "start"]

