@echo off
chcp 65001 >nul
echo Запуск очистки базы данных...
echo.
echo Для принудительной очистки (без подтверждения) используйте: clear_db_force.bat
echo.
python clear_database.py
pause

