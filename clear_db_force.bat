@echo off
chcp 65001 >nul
echo Запуск принудительной очистки базы данных...
python clear_database.py --force
pause

