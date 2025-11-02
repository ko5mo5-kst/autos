"""
Скрипт для миграции базы данных - добавляет новые поля
"""
from database import engine, Base, ImageAnalysis, DefectFeedback
from sqlalchemy import inspect, text
import os

def migrate_database():
    """Добавляет новые поля в существующую БД"""
    
    # Проверяем наличие таблицы
    inspector = inspect(engine)
    
    if 'images' in inspector.get_table_names():
        print("Таблица images существует")
        
        # Получаем список существующих колонок
        columns = [col['name'] for col in inspector.get_columns('images')]
        print(f"Существующие колонки: {columns}")
        
        # Проверяем, нужно ли добавить новые поля
        needs_migration = False
        
        if 'defects_detail' not in columns:
            print("Добавляем поле defects_detail...")
            try:
                with engine.begin() as conn:
                    # SQLite поддерживает TEXT для JSON данных
                    conn.execute(text("ALTER TABLE images ADD COLUMN defects_detail TEXT"))
                needs_migration = True
                print("✓ Поле defects_detail добавлено")
            except Exception as e:
                print(f"Ошибка при добавлении defects_detail: {e}")
        
        if 'visualization_path' not in columns:
            print("Добавляем поле visualization_path...")
            try:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE images ADD COLUMN visualization_path TEXT"))
                needs_migration = True
                print("✓ Поле visualization_path добавлено")
            except Exception as e:
                print(f"Ошибка при добавлении visualization_path: {e}")
        
        # Проверяем таблицу defect_feedback
        if 'defect_feedback' not in inspector.get_table_names():
            print("Создаем таблицу defect_feedback...")
            try:
                Base.metadata.create_all(bind=engine)
                needs_migration = True
                print("[OK] Таблица defect_feedback создана")
            except Exception as e:
                print(f"Ошибка при создании таблицы defect_feedback: {e}")
        
        if not needs_migration:
            print("Миграция не требуется - все поля уже существуют")
        else:
            print("\n[OK] Миграция базы данных завершена успешно!")
    else:
        print("Таблица images не существует - будет создана при первом запуске")
        # Просто создаем таблицы
        Base.metadata.create_all(bind=engine)
        print("[OK] Таблицы созданы")

if __name__ == "__main__":
    print("=" * 50)
    print("Миграция базы данных")
    print("=" * 50)
    migrate_database()
    print("=" * 50)

