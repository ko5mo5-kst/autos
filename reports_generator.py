"""
Генератор отчетов - создает папки с датой и сохраняет фото и TXT отчеты
"""
import os
import json
from datetime import datetime
from pathlib import Path
import shutil


def generate_report(image_data, report_dir="reports"):
    """
    Генерирует отчет для изображения:
    - Создает папку с датой_числом (дата_порядковый_номер_за_день)
    - Копирует изображение с маркировкой
    - Создает TXT отчет
    """
    # Создаем директорию reports если её нет
    os.makedirs(report_dir, exist_ok=True)
    
    # Получаем дату
    if isinstance(image_data.upload_timestamp, datetime):
        upload_date = image_data.upload_timestamp
    else:
        try:
            upload_date = datetime.fromisoformat(str(image_data.upload_timestamp).replace('Z', '+00:00'))
        except ValueError:
            # Пробуем парсить как строку в формате SQLite
            try:
                upload_date = datetime.strptime(str(image_data.upload_timestamp), '%Y-%m-%d %H:%M:%S.%f')
            except ValueError:
                upload_date = datetime.now()
    
    date_str = upload_date.strftime("%Y%m%d")
    
    # Подсчитываем количество уже существующих отчетов за этот день
    existing_reports = []
    if os.path.exists(report_dir):
        try:
            existing_reports = [d for d in os.listdir(report_dir) 
                               if os.path.isdir(os.path.join(report_dir, d)) and d.startswith(date_str)]
        except OSError:
            existing_reports = []
    
    # Определяем порядковый номер
    if existing_reports:
        # Извлекаем номера из существующих папок
        numbers = []
        for rep in existing_reports:
            parts = rep.split('_')
            if len(parts) >= 2:
                try:
                    numbers.append(int(parts[-1]))
                except ValueError:
                    pass
        next_number = max(numbers) + 1 if numbers else 1
    else:
        next_number = 1
    
    # Создаем папку с именем дата_число
    folder_name = f"{date_str}_{next_number}"
    report_folder = os.path.join(report_dir, folder_name)
    os.makedirs(report_folder, exist_ok=True)
    
    # Копируем изображение с маркировкой (если есть)
    if image_data.visualization_path and os.path.exists(image_data.visualization_path):
        vis_filename = f"annotated_{os.path.basename(image_data.file_path)}"
        vis_dest = os.path.join(report_folder, vis_filename)
        shutil.copy2(image_data.visualization_path, vis_dest)
    else:
        # Если нет визуализации, копируем оригинал
        orig_filename = f"original_{os.path.basename(image_data.file_path)}"
        orig_dest = os.path.join(report_folder, orig_filename)
        if os.path.exists(image_data.file_path):
            shutil.copy2(image_data.file_path, orig_dest)
    
    # Генерируем TXT отчет
    report_path = os.path.join(report_folder, "report.txt")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("ОТЧЕТ ОБ АНАЛИЗЕ КАЧЕСТВА ПРОКРАШИВАНИЯ\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Дата анализа: {upload_date.strftime('%d.%m.%Y %H:%M:%S')}\n")
        f.write(f"Имя файла: {image_data.filename}\n")
        f.write(f"Статус: {'ОБНАРУЖЕНЫ ДЕФЕКТЫ' if image_data.status == 'defect' else 'БЕЗ ДЕФЕКТОВ'}\n\n")
        
        f.write("-" * 80 + "\n")
        f.write("КРАТКАЯ СТАТИСТИКА\n")
        f.write("-" * 80 + "\n")
        
        if image_data.defect_area_percent > 0:
            f.write(f"Общая площадь дефектов: {image_data.defect_area_percent}%\n")
        
        if image_data.defect_types:
            f.write("\nТипы дефектов:\n")
            for defect_type, percent in image_data.defect_types.items():
                f.write(f"  - {defect_type}: {percent}%\n")
        
        f.write("\n" + "-" * 80 + "\n")
        f.write("ДЕТАЛЬНОЕ ОПИСАНИЕ ДЕФЕКТОВ\n")
        f.write("-" * 80 + "\n\n")
        
        defects_detail = image_data.defects_detail or []
        
        if defects_detail:
            for i, defect in enumerate(defects_detail, 1):
                f.write(f"Дефект #{i}\n")
                f.write(f"  Тип: {defect.get('type', 'Неизвестно')}\n")
                f.write(f"  Площадь: {defect.get('area_percent', 0)}%\n")
                
                if 'length_px' in defect:
                    f.write(f"  Длина: {defect['length_px']:.0f} пикселей\n")
                if 'depth' in defect:
                    f.write(f"  Глубина: {defect['depth']:.1f}\n")
                if 'thickness' in defect:
                    f.write(f"  Толщина: {defect['thickness']:.1f} пикселей\n")
                if 'location' in defect:
                    loc = defect['location']
                    f.write(f"  Расположение: ({loc[0]:.0f}, {loc[1]:.0f})\n")
                if 'description' in defect:
                    f.write(f"  Описание: {defect['description']}\n")
                
                f.write("\n")
        else:
            f.write("Дефектов не обнаружено.\n\n")
        
        f.write("=" * 80 + "\n")
        f.write(f"Отчет сгенерирован: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n")
        f.write("=" * 80 + "\n")
    
    return report_folder


if __name__ == "__main__":
    print("Генератор отчетов готов к использованию")

