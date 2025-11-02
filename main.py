"""
FastAPI приложение для системы контроля качества прокрашивания
"""
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date, timedelta
from typing import List, Optional
import os
import shutil
from pathlib import Path

from database import init_db, get_db, ImageAnalysis, DailyDefects, DefectFeedback
from ml_model.analyzer import analyzer
from pydantic import BaseModel

# Создаем директории
os.makedirs("uploads", exist_ok=True)
os.makedirs("database", exist_ok=True)

# Инициализация БД
init_db()

# Проверяем и выполняем миграцию при необходимости
try:
    from migrate_db import migrate_database
    import sys
    migrate_database()
except Exception as e:
    print(f"Ошибка при миграции БД: {e}", file=sys.stderr)
    print("Попробуйте запустить python migrate_db.py вручную")

app = FastAPI(title="Система контроля качества прокрашивания", version="1.0.0")

# CORS middleware для работы с React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic схемы
class ImageAnalysisResponse(BaseModel):
    id: int
    filename: str
    upload_timestamp: datetime
    status: str
    defect_types: dict
    defect_area_percent: float
    defects_detail: List[dict] = []
    visualization_path: Optional[str] = None

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_images: int
    total_defects: int
    today_images: int
    daily_defects: List[dict]


class ImageListResponse(BaseModel):
    images: List[ImageAnalysisResponse]
    total: int
    page: int
    page_size: int


class DefectFeedbackRequest(BaseModel):
    image_id: int
    defect_id: Optional[int] = None  # Если None - отмечается весь образ как без дефектов
    feedback_type: str  # "false_positive" или "confirmed"
    defect_type: Optional[str] = None
    location: Optional[List[float]] = None
    area_percent: Optional[float] = None
    notes: Optional[str] = None


@app.get("/")
def read_root():
    return {"message": "Система контроля качества прокрашивания API"}


@app.post("/api/upload", response_model=ImageAnalysisResponse)
async def upload_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Загружает изображение и анализирует его на дефекты
    """
    # Проверка формата
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Файл должен быть изображением")
    
    # Создаем директорию uploads если её нет
    uploads_dir = "uploads"
    os.makedirs(uploads_dir, exist_ok=True)
    
    # Сохраняем файл
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = Path(file.filename).suffix if file.filename else ".jpg"
    
    # Очищаем имя файла от недопустимых символов для Windows и кириллицы
    # OpenCV не может работать с путями, содержащими кириллицу
    if file.filename:
        # Удаляем все не-ASCII символы и заменяем на безопасные
        safe_filename = ""
        for c in file.filename:
            if c.isascii() and (c.isalnum() or c in ".-_"):
                safe_filename += c
            elif c.isalnum():
                # Оставляем только латинские буквы и цифры
                safe_filename += c if ord(c) < 128 else "_"
            else:
                safe_filename += "_"
        
        # Удаляем расширение для обработки
        name_part, ext_part = os.path.splitext(safe_filename)
        if not name_part or not name_part.strip():
            name_part = "image"
        
        # Используем только латинские символы и цифры
        safe_filename = "".join(c if c.isalnum() or c in ".-_" else "_" for c in name_part)
        if not safe_filename or len(safe_filename) < 3:
            safe_filename = "image"
        
        safe_filename = safe_filename[:50] + ext_part  # Ограничиваем длину
    else:
        safe_filename = f"image_{timestamp}" + file_extension
    
    filename = f"{timestamp}_{safe_filename}"
    file_path = os.path.join(uploads_dir, filename)
    
    try:
        # Сохраняем файл
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Проверяем что файл действительно сохранился
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            raise ValueError("Файл не был сохранен или пуст")
        
        # Анализируем изображение
        analysis_result = analyzer.analyze_image(file_path)
        
        # Сохраняем результат в БД
        # Преобразуем defects_detail в JSON-совместимый формат
        defects_detail = analysis_result.get("defects_detail", [])
        if defects_detail and isinstance(defects_detail, list):
            # Убеждаемся что все элементы можно сериализовать
            try:
                import json
                json.dumps(defects_detail)  # Проверка сериализации
            except (TypeError, ValueError) as e:
                print(f"Предупреждение: проблемы с сериализацией defects_detail: {e}")
                defects_detail = []
        
        # Обрабатываем visualization_path - может быть None
        vis_path = analysis_result.get("visualization_path")
        if vis_path is None:
            vis_path = None
        elif not isinstance(vis_path, str):
            vis_path = str(vis_path) if vis_path else None
        
        db_image = ImageAnalysis(
            filename=file.filename or safe_filename,
            upload_timestamp=datetime.utcnow(),
            status="defect" if analysis_result.get("has_defect", False) else "ok",
            defect_types=analysis_result.get("defect_types", {}) or {},
            defect_area_percent=analysis_result.get("defect_area_percent", 0.0) or 0.0,
            file_path=file_path,
            defects_detail=defects_detail,
            visualization_path=vis_path
        )
        
        db.add(db_image)
        db.commit()
        db.refresh(db_image)
        
        # Генерируем отчет после коммита (чтобы был ID)
        try:
            from reports_generator import generate_report
            # Обновляем объект из БД для получения всех полей
            db.refresh(db_image)
            report_folder = generate_report(db_image)
            print(f"Отчет создан в папке: {report_folder}")
        except Exception as e:
            import traceback
            print(f"Предупреждение: не удалось создать отчет: {e}")
            traceback.print_exc()
        
        # Обновляем статистику по дням
        today = date.today()
        daily_stat = db.query(DailyDefects).filter(DailyDefects.date == today).first()
        
        if analysis_result["has_defect"]:
            if daily_stat:
                daily_stat.defect_count += 1
            else:
                daily_stat = DailyDefects(date=today, defect_count=1)
                db.add(daily_stat)
            db.commit()
        else:
            # Если нет дефектов, всё равно создаем запись для статистики (опционально)
            if not daily_stat:
                daily_stat = DailyDefects(date=today, defect_count=0)
                db.add(daily_stat)
                db.commit()
        
        return db_image
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"ОШИБКА при загрузке файла {file.filename}:")
        print(error_details)
        
        # Удаляем файл в случае ошибки
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        # Возвращаем детальное сообщение об ошибке
        error_message = str(e)
        if "defects_detail" in error_message or "visualization_path" in error_message:
            error_message += " (Возможно требуется миграция БД. Запустите: python migrate_db.py)"
        
        raise HTTPException(status_code=500, detail=f"Ошибка обработки изображения: {error_message}")


@app.get("/api/images", response_model=ImageListResponse)
def get_images(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    """
    Возвращает список загруженных изображений с пагинацией
    """
    offset = (page - 1) * page_size
    
    images = db.query(ImageAnalysis).order_by(ImageAnalysis.upload_timestamp.desc()).offset(offset).limit(page_size).all()
    total = db.query(ImageAnalysis).count()
    
    # Убеждаемся что visualization_path корректно обрабатывается
    for img in images:
        if img.visualization_path is None:
            img.visualization_path = None  # Явно устанавливаем None
    
    return {
        "images": images,
        "total": total,
        "page": page,
        "page_size": page_size
    }


@app.get("/api/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    """
    Возвращает статистику для дашборда
    """
    # Всего изображений
    total_images = db.query(ImageAnalysis).count()
    
    # Всего дефектов
    total_defects = db.query(ImageAnalysis).filter(ImageAnalysis.status == "defect").count()
    
    # Изображений за сегодня
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_images = db.query(ImageAnalysis).filter(ImageAnalysis.upload_timestamp >= today_start).count()
    
    # Статистика по дням (последние 30 дней)
    thirty_days_ago = date.today() - timedelta(days=30)
    daily_stats = db.query(DailyDefects).filter(DailyDefects.date >= thirty_days_ago).order_by(DailyDefects.date).all()
    
    daily_defects = [
        {
            "date": str(stat.date),
            "count": stat.defect_count
        }
        for stat in daily_stats
    ]
    
    return {
        "total_images": total_images,
        "total_defects": total_defects,
        "today_images": today_images,
        "daily_defects": daily_defects
    }


@app.get("/api/images/{image_id}", response_model=ImageAnalysisResponse)
def get_image(image_id: int, db: Session = Depends(get_db)):
    """
    Возвращает информацию об изображении по ID
    """
    image = db.query(ImageAnalysis).filter(ImageAnalysis.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    return image


@app.get("/api/images/{image_id}/file")
def get_image_file(image_id: int, db: Session = Depends(get_db)):
    """
    Возвращает файл изображения
    """
    from fastapi.responses import FileResponse
    
    image = db.query(ImageAnalysis).filter(ImageAnalysis.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    
    if not os.path.exists(image.file_path):
        raise HTTPException(status_code=404, detail="Файл не найден")
    
    return FileResponse(image.file_path)


@app.get("/api/images/{image_id}/visualization")
def get_image_visualization(image_id: int, db: Session = Depends(get_db)):
    """
    Возвращает изображение с визуализацией дефектов
    """
    from fastapi.responses import FileResponse
    
    image = db.query(ImageAnalysis).filter(ImageAnalysis.id == image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    
    # Если есть визуализация, возвращаем её, иначе оригинал
    vis_path = image.visualization_path if image.visualization_path and os.path.exists(image.visualization_path) else image.file_path
    
    if not os.path.exists(vis_path):
        raise HTTPException(status_code=404, detail="Файл визуализации не найден")
    
    return FileResponse(vis_path)


@app.post("/api/feedback")
def submit_feedback(
    feedback: DefectFeedbackRequest,
    db: Session = Depends(get_db)
):
    """
    Сохраняет обратную связь пользователя о дефектах для обучения модели
    """
    # Проверяем существование изображения
    image = db.query(ImageAnalysis).filter(ImageAnalysis.id == feedback.image_id).first()
    if not image:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    
    # Сохраняем обратную связь
    db_feedback = DefectFeedback(
        image_id=feedback.image_id,
        defect_id=feedback.defect_id,
        feedback_type=feedback.feedback_type,
        defect_type=feedback.defect_type,
        location=feedback.location,
        area_percent=feedback.area_percent,
        notes=feedback.notes
    )
    
    db.add(db_feedback)
    
    # НЕ меняем статус изображения автоматически при обратной связи
    # Статус будет пересчитан при следующем анализе
    
    db.commit()
    db.refresh(db_feedback)
    
    # Запускаем обучение модели на основе новой обратной связи
    try:
        from ml_model.trainer import train_model_from_feedback
        train_model_from_feedback(db)
        print(f"Модель обновлена после обратной связи ID: {db_feedback.id}")
    except Exception as e:
        print(f"Предупреждение: не удалось обновить модель после обратной связи: {e}")
    
    return {
        "id": db_feedback.id,
        "message": "Обратная связь сохранена. Модель обновлена и будет использовать эти данные для улучшения точности."
    }


@app.get("/api/feedback/stats")
def get_feedback_stats(db: Session = Depends(get_db)):
    """
    Возвращает статистику обратной связи
    """
    total_feedback = db.query(DefectFeedback).count()
    false_positives = db.query(DefectFeedback).filter(DefectFeedback.feedback_type == "false_positive").count()
    confirmed = db.query(DefectFeedback).filter(DefectFeedback.feedback_type == "confirmed").count()
    
    return {
        "total_feedback": total_feedback,
        "false_positives": false_positives,
        "confirmed": confirmed
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

