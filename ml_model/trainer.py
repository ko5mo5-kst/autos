"""
Модуль для обучения модели на основе обратной связи пользователя
"""
import os
import json
import numpy as np
import cv2
from sqlalchemy.orm import Session
from database import DefectFeedback, ImageAnalysis
from typing import List, Dict
import pickle


class ModelTrainer:
    """Тренер модели для обучения на основе обратной связи"""
    
    def __init__(self, feedback_db: Session):
        self.feedback_db = feedback_db
        self.training_data_dir = "ml_model/training_data"
        os.makedirs(self.training_data_dir, exist_ok=True)
    
    def collect_feedback_data(self) -> Dict:
        """
        Собирает данные обратной связи для обучения
        """
        # Получаем все записи об обратной связи
        feedbacks = self.feedback_db.query(DefectFeedback).all()
        
        false_positives = []
        confirmed_defects = []
        
        for feedback in feedbacks:
            if feedback.feedback_type == "false_positive":
                # Получаем изображение
                image = self.feedback_db.query(ImageAnalysis).filter(
                    ImageAnalysis.id == feedback.image_id
                ).first()
                
                if image and os.path.exists(image.file_path):
                    false_positives.append({
                        "image_path": image.file_path,
                        "defect_type": feedback.defect_type,
                        "location": feedback.location,
                        "area_percent": feedback.area_percent
                    })
            elif feedback.feedback_type == "confirmed":
                image = self.feedback_db.query(ImageAnalysis).filter(
                    ImageAnalysis.id == feedback.image_id
                ).first()
                
                if image and os.path.exists(image.file_path):
                    confirmed_defects.append({
                        "image_path": image.file_path,
                        "defect_type": feedback.defect_type,
                        "location": feedback.location,
                        "area_percent": feedback.area_percent
                    })
        
        return {
            "false_positives": false_positives,
            "confirmed": confirmed_defects,
            "total_feedback": len(feedbacks)
        }
    
    def update_analyzer_thresholds(self, training_data: Dict) -> None:
        """
        Обновляет пороги анализатора на основе обратной связи
        """
        # Импортируем анализатор
        from ml_model.analyzer import analyzer
        
        # Анализируем данные о ложных срабатываниях
        false_positives = training_data.get("false_positives", [])
        
        if false_positives:
            # Вычисляем статистику по ложным срабатываниям
            areas = [fp.get("area_percent", 0) for fp in false_positives if fp.get("area_percent")]
            
            if areas:
                mean_area = np.mean(areas)
                std_area = np.std(areas)
                
                # Обновляем порог, чтобы исключить типичные ложные срабатывания
                # Используем среднее + 2 сигмы для нового порога
                new_threshold = mean_area + 2 * std_area
                
                # Обновляем порог, но не ниже минимального (2.5%)
                new_threshold = max(2.5, new_threshold)
                
                # Обновляем только порог финального решения, порог обнаружения остается низким
                if new_threshold > analyzer.final_decision_threshold:
                    old_threshold = analyzer.final_decision_threshold
                    analyzer.final_decision_threshold = min(new_threshold, 5.0)  # Ограничиваем максимум 5%
                    print(f"Обновление порога финального решения: {old_threshold}% -> {analyzer.final_decision_threshold:.2f}%")
                
                # Сохраняем обновленный порог
                self.save_thresholds(analyzer)
    
    def save_thresholds(self, analyzer) -> None:
        """Сохраняет текущие пороги в файл"""
        thresholds_file = os.path.join(self.training_data_dir, "thresholds.json")
        
        thresholds = {
            "detection_min_area_percent": analyzer.detection_min_area_percent,
            "final_decision_threshold": analyzer.final_decision_threshold,
            "min_contour_area_ratio": analyzer.min_contour_area_ratio,
            "scratch_min_length_ratio": analyzer.scratch_min_length_ratio,
            "deformation_min_area_ratio": analyzer.deformation_min_area_ratio
        }
        
        with open(thresholds_file, 'w', encoding='utf-8') as f:
            json.dump(thresholds, f, indent=2, ensure_ascii=False)
    
    def load_thresholds(self, analyzer) -> None:
        """Загружает сохраненные пороги из файла"""
        thresholds_file = os.path.join(self.training_data_dir, "thresholds.json")
        
        if os.path.exists(thresholds_file):
            try:
                with open(thresholds_file, 'r', encoding='utf-8') as f:
                    thresholds = json.load(f)
                
                analyzer.detection_min_area_percent = thresholds.get("detection_min_area_percent", 0.3)
                analyzer.final_decision_threshold = thresholds.get("final_decision_threshold", 2.5)
                analyzer.min_contour_area_ratio = thresholds.get("min_contour_area_ratio", 0.001)
                analyzer.scratch_min_length_ratio = thresholds.get("scratch_min_length_ratio", 0.015)
                analyzer.deformation_min_area_ratio = thresholds.get("deformation_min_area_ratio", 0.003)
                
                print(f"Пороги загружены из {thresholds_file}")
            except Exception as e:
                print(f"Ошибка загрузки порогов: {e}")


def train_model_from_feedback(db: Session):
    """
    Обучает модель на основе обратной связи пользователя
    """
    trainer = ModelTrainer(db)
    
    # Собираем данные обратной связи
    training_data = trainer.collect_feedback_data()
    
    if training_data["total_feedback"] == 0:
        print("Нет данных обратной связи для обучения")
        return
    
    print(f"Найдено {len(training_data['false_positives'])} ложных срабатываний")
    print(f"Найдено {len(training_data['confirmed'])} подтвержденных дефектов")
    
    # Обновляем пороги анализатора
    trainer.update_analyzer_thresholds(training_data)
    
    print("Обучение модели завершено")

