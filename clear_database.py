"""
Скрипт для полной очистки базы данных
ВНИМАНИЕ: Это удалит все данные из базы данных!
"""
from database import engine, Base, ImageAnalysis, DailyDefects
from sqlalchemy import text
import os
import shutil

def clear_database(force=False):
    """Очищает всю базу данных"""
    
    print("=" * 60)
    print("ОЧИСТКА БАЗЫ ДАННЫХ")
    print("=" * 60)
    print()
    print("ВНИМАНИЕ: Это действие удалит:")
    print("  - Все записи об изображениях")
    print("  - Всю статистику по дням")
    print()
    
    if not force:
        try:
            confirmation = input("Вы уверены? Введите 'ДА' для подтверждения: ")
            if confirmation != 'ДА':
                print("Очистка отменена.")
                return
        except (EOFError, KeyboardInterrupt):
            print("\nОчистка отменена (нет возможности ввода).")
            print("Для автоматической очистки используйте: python clear_database.py --force")
            return
    
    try:
        with engine.begin() as conn:
            # Удаляем все записи из таблиц
            print("Удаление записей из таблицы images...")
            conn.execute(text("DELETE FROM images"))
            print("[OK] Записи из images удалены")
            
            print("Удаление записей из таблицы daily_defects...")
            conn.execute(text("DELETE FROM daily_defects"))
            print("[OK] Записи из daily_defects удалены")
        
        print()
        print("=" * 60)
        print("[OK] БАЗА ДАННЫХ УСПЕШНО ОЧИЩЕНА")
        print("=" * 60)
        
        # Опционально: удаляем папки с загруженными файлами
        if force:
            clear_files = 'y'
            print("\nРежим принудительной очистки - удаление файлов включено")
        else:
            try:
                clear_files = input("\nУдалить также все загруженные файлы и отчеты? (y/n): ")
            except (EOFError, KeyboardInterrupt):
                clear_files = 'n'
                print("\nПропускаем очистку файлов")
        
        if clear_files.lower() == 'y':
            # Очищаем папку uploads (но не удаляем саму папку)
            uploads_dir = "uploads"
            if os.path.exists(uploads_dir):
                for item in os.listdir(uploads_dir):
                    item_path = os.path.join(uploads_dir, item)
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                    else:
                        os.remove(item_path)
                print("[OK] Папка uploads очищена")
            
            # Очищаем папку reports
            reports_dir = "reports"
            if os.path.exists(reports_dir):
                for item in os.listdir(reports_dir):
                    item_path = os.path.join(reports_dir, item)
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                    else:
                        os.remove(item_path)
                print("[OK] Папка reports очищена")
            
            # Очищаем папку visualizations
            visualizations_dir = os.path.join("uploads", "visualizations")
            if os.path.exists(visualizations_dir):
                for item in os.listdir(visualizations_dir):
                    item_path = os.path.join(visualizations_dir, item)
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                    else:
                        os.remove(item_path)
                print("[OK] Папка visualizations очищена")
        else:
            print("Файлы сохранены")
        
    except Exception as e:
        print(f"ОШИБКА при очистке базы данных: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import sys
    force = '--force' in sys.argv or '-f' in sys.argv
    if force:
        print("Режим принудительной очистки (без подтверждения)")
    clear_database(force=force)

