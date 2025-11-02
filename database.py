from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON, Date
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, date
import os

# База данных SQLite
DATABASE_URL = "sqlite:///./database/quality_control.db"

# Создаем директорию для БД если её нет
os.makedirs("database", exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class ImageAnalysis(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    upload_timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String)  # "ok" or "defect"
    defect_types = Column(JSON)  # {"пропуск": 3.5, "затёк": 1.2}
    defect_area_percent = Column(Float, default=0.0)
    file_path = Column(String)  # Путь к сохраненному файлу
    defects_detail = Column(JSON, default=[], nullable=True)  # Детальная информация о каждом дефекте
    visualization_path = Column(String, nullable=True)  # Путь к изображению с обводкой


class DailyDefects(Base):
    __tablename__ = "daily_defects"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, unique=True, index=True)
    defect_count = Column(Integer, default=0)


class DefectFeedback(Base):
    """Обратная связь пользователя о дефектах для обучения модели"""
    __tablename__ = "defect_feedback"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, index=True)  # ID изображения
    defect_id = Column(Integer, nullable=True)  # ID конкретного дефекта (если null - весь образ)
    feedback_type = Column(String)  # "false_positive" - ложное срабатывание, "confirmed" - подтверждено
    defect_type = Column(String, nullable=True)  # Тип дефекта (царапина, деформация и т.д.)
    location = Column(JSON, nullable=True)  # Координаты дефекта
    area_percent = Column(Float, nullable=True)  # Площадь дефекта
    feedback_timestamp = Column(DateTime, default=datetime.utcnow)
    notes = Column(String, nullable=True)  # Дополнительные заметки


def init_db():
    """Инициализация базы данных"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency для получения сессии БД"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

