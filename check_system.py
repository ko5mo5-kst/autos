"""
Скрипт для проверки работоспособности системы
"""
import os
import sys

def check_system():
    """Проверяет основные компоненты системы"""
    print("=" * 60)
    print("ПРОВЕРКА СИСТЕМЫ")
    print("=" * 60)
    
    errors = []
    warnings = []
    
    # Проверка Python версии
    print("\n1. Проверка Python...")
    if sys.version_info < (3, 10):
        errors.append(f"Требуется Python 3.10+, текущая версия: {sys.version}")
    else:
        print(f"   [OK] Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    # Проверка директорий
    print("\n2. Проверка директорий...")
    dirs = ["uploads", "database", "reports", "uploads/visualizations"]
    for dir_path in dirs:
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            print(f"   [OK] Создана директория: {dir_path}")
        else:
            print(f"   [OK] Директория существует: {dir_path}")
    
    # Проверка зависимостей
    print("\n3. Проверка зависимостей...")
    required_modules = [
        "fastapi", "uvicorn", "sqlalchemy", "cv2", "numpy", 
        "PIL", "pydantic"
    ]
    
    for module_name in required_modules:
        try:
            if module_name == "PIL":
                __import__("PIL")
            elif module_name == "cv2":
                __import__("cv2")
            else:
                __import__(module_name)
            print(f"   [OK] {module_name}")
        except ImportError:
            errors.append(f"Модуль {module_name} не установлен")
            print(f"   [ERROR] {module_name} не установлен")
    
    # Проверка базы данных
    print("\n4. Проверка базы данных...")
    try:
        from database import engine, ImageAnalysis
        from sqlalchemy import inspect
        
        inspector = inspect(engine)
        if 'images' in inspector.get_table_names():
            columns = [col['name'] for col in inspector.get_columns('images')]
            required_columns = ['id', 'filename', 'upload_timestamp', 'status', 
                              'defect_types', 'defect_area_percent', 'file_path',
                              'defects_detail', 'visualization_path']
            
            missing_columns = [col for col in required_columns if col not in columns]
            if missing_columns:
                warnings.append(f"Отсутствуют колонки в БД: {missing_columns}")
                print(f"   [WARNING] Отсутствуют колонки: {missing_columns}")
                print("   Запустите: python migrate_db.py")
            else:
                print(f"   [OK] Таблица images существует с {len(columns)} колонками")
        else:
            errors.append("Таблица images не найдена в БД")
            print("   [ERROR] Таблица images не найдена")
    except Exception as e:
        errors.append(f"Ошибка проверки БД: {e}")
        print(f"   [ERROR] {e}")
    
    # Итоги
    print("\n" + "=" * 60)
    if errors:
        print("НАЙДЕНЫ ОШИБКИ:")
        for error in errors:
            print(f"  - {error}")
        return False
    elif warnings:
        print("НАЙДЕНЫ ПРЕДУПРЕЖДЕНИЯ:")
        for warning in warnings:
            print(f"  - {warning}")
        print("\n[OK] Система готова к работе (с предупреждениями)")
        return True
    else:
        print("[OK] ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
        print("Система готова к работе!")
        return True

if __name__ == "__main__":
    success = check_system()
    sys.exit(0 if success else 1)

