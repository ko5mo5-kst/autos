"""
ML модуль для анализа изображений на дефекты прокрашивания.
Использует алгоритмы компьютерного зрения для реального обнаружения дефектов.
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple
import os


class PaintDefectAnalyzer:
    """Анализатор дефектов прокрашивания с классификацией и визуализацией"""
    
    def __init__(self):
        # Пороги для детекции (низкие для обнаружения всех дефектов)
        self.detection_min_area_percent = 0.3  # Минимальная площадь для обнаружения дефекта (в %)
        # Порог для финального решения (выше для исключения ложных срабатываний)
        self.final_decision_threshold = 2.5  # Порог для решения "есть дефект" (в %)
        
        self.min_contour_area_ratio = 0.001  # 0.1% от площади изображения для контура (более чувствительно)
        self.scratch_min_length_ratio = 0.015  # Минимальная длина царапины (1.5% от диагонали)
        self.deformation_min_area_ratio = 0.003  # Минимальная площадь деформации (0.3%)
        
    def analyze_image(self, image_path: str) -> Dict:
        """
        Анализирует изображение и возвращает детальные результаты с визуализацией
        
        Returns:
            {
                "has_defect": bool,
                "defect_types": dict,
                "defect_area_percent": float,
                "defects_detail": List[dict],  # Детальная информация о каждом дефекте
                "visualization_path": str      # Путь к изображению с обводкой
            }
        """
        try:
            # Загружаем изображение
            # Используем numpy для загрузки, если путь содержит не-ASCII символы
            # OpenCV не может читать файлы с Unicode путями напрямую
            if any(ord(c) > 127 for c in image_path):
                # Читаем через numpy array для поддержки Unicode путей
                img_array = np.fromfile(image_path, dtype=np.uint8)
                img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            else:
                img = cv2.imread(image_path)
            
            if img is None:
                raise ValueError(f"Не удалось загрузить изображение: {image_path}")
            
            # Преобразуем в RGB
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img_bgr = img.copy()  # Для OpenCV операций
            
            # Анализируем изображение
            result = self._detailed_analysis(img_rgb, img_bgr, image_path)
            
            return result
            
        except Exception as e:
            print(f"Ошибка анализа изображения: {e}")
            import traceback
            traceback.print_exc()
            return {
                "has_defect": False,
                "defect_types": {},
                "defect_area_percent": 0.0,
                "defects_detail": [],
                "visualization_path": None
            }
    
    def _detailed_analysis(self, img_rgb: np.ndarray, img_bgr: np.ndarray, image_path: str) -> Dict:
        """
        Детальный анализ изображения с классификацией дефектов
        """
        h, w = img_rgb.shape[:2]
        total_pixels = h * w
        diagonal = np.sqrt(h**2 + w**2)
        
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
        
        # Вычисляем базовые статистики
        mean_intensity = np.mean(gray)
        std_intensity = np.std(gray)
        median_intensity = np.median(gray)
        
        # Нормализуем изображение для более стабильного анализа
        gray_norm = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
        
        # Инициализация результатов
        defect_types = {}
        defects_detail = []
        total_defect_area = 0.0
        
        # Создаем копию для визуализации
        vis_img = img_bgr.copy()
        
        # 1. ДЕТЕКЦИЯ ЦАРАПИН (Scratch Detection)
        scratches = self._detect_scratches(gray_norm, diagonal)
        if scratches:
            scratch_area = sum([cv2.contourArea(s['contour']) for s in scratches])
            scratch_percent = (scratch_area / total_pixels) * 100
            
            if scratch_percent >= self.detection_min_area_percent:
                defect_types["царапина"] = round(scratch_percent, 2)
                total_defect_area += scratch_percent
                
                for i, scratch in enumerate(scratches):
                    # Обводим царапину
                    cv2.drawContours(vis_img, [scratch['contour']], -1, (0, 0, 255), 3)
                    # Добавляем стрелку
                    self._draw_arrow(vis_img, scratch['center'], scratch['direction'], (0, 0, 255))
                    
                    area_percent = round((cv2.contourArea(scratch['contour']) / total_pixels) * 100, 2)
                    defects_detail.append({
                        "type": "царапина",
                        "id": i + 1,
                        "area_percent": area_percent,
                        "length_px": scratch['length'],
                        "location": scratch['center'],
                        "description": f"Царапина длиной {scratch['length']:.0f}px, площадь {area_percent:.2f}%"
                    })
        
        # 2. ДЕТЕКЦИЯ ДЕФОРМАЦИЙ И ВПАДИН (Deformation Detection)
        deformations = self._detect_deformations(gray_norm, mean_intensity, std_intensity)
        if deformations:
            deformation_area = sum([cv2.contourArea(d['contour']) for d in deformations])
            deformation_percent = (deformation_area / total_pixels) * 100
            
            if deformation_percent >= self.detection_min_area_percent:
                defect_types["деформация"] = round(deformation_percent, 2)
                total_defect_area += deformation_percent
                
                for i, deformation in enumerate(deformations):
                    # Обводим деформацию кругом
                    center = tuple(map(int, deformation['center']))
                    radius = int(np.sqrt(cv2.contourArea(deformation['contour']) / np.pi))
                    cv2.circle(vis_img, center, radius, (0, 0, 255), 3)
                    cv2.circle(vis_img, center, 5, (0, 0, 255), -1)
                    
                    area_percent = round((cv2.contourArea(deformation['contour']) / total_pixels) * 100, 2)
                    defects_detail.append({
                        "type": "деформация",
                        "id": i + 1,
                        "area_percent": area_percent,
                        "depth": deformation['depth'],
                        "location": deformation['center'],
                        "description": f"Деформация/впадина глубиной {deformation['depth']:.1f}, площадь {area_percent:.2f}%"
                    })
        
        # 3. ДЕТЕКЦИЯ ПРОПУСКОВ ПОКРЫТИЯ (Paint Skip Detection)
        paint_skips = self._detect_paint_skips(gray_norm, mean_intensity, std_intensity)
        if paint_skips:
            skip_area = sum([cv2.contourArea(s['contour']) for s in paint_skips])
            skip_percent = (skip_area / total_pixels) * 100
            
            if skip_percent >= self.detection_min_area_percent:
                defect_types["пропуск"] = round(skip_percent, 2)
                total_defect_area += skip_percent
                
                for i, skip in enumerate(paint_skips):
                    # Обводим пропуск
                    cv2.drawContours(vis_img, [skip['contour']], -1, (0, 0, 255), 3)
                    # Рисуем крестик в центре
                    center = tuple(map(int, skip['center']))
                    size = 10
                    cv2.line(vis_img, (center[0] - size, center[1] - size), 
                            (center[0] + size, center[1] + size), (0, 0, 255), 2)
                    cv2.line(vis_img, (center[0] - size, center[1] + size), 
                            (center[0] + size, center[1] - size), (0, 0, 255), 2)
                    
                    area_percent = round((cv2.contourArea(skip['contour']) / total_pixels) * 100, 2)
                    defects_detail.append({
                        "type": "пропуск покрытия",
                        "id": i + 1,
                        "area_percent": area_percent,
                        "intensity_diff": skip['intensity_diff'],
                        "location": skip['center'],
                        "description": f"Пропуск покрытия (непрокрас), площадь {area_percent:.2f}%"
                    })
        
        # 4. ДЕТЕКЦИЯ ЗАТЁКОВ (Paint Flow/Overflow)
        paint_flows = self._detect_paint_flows(gray_norm, mean_intensity, std_intensity)
        if paint_flows:
            flow_area = sum([cv2.contourArea(f['contour']) for f in paint_flows])
            flow_percent = (flow_area / total_pixels) * 100
            
            if flow_percent >= self.detection_min_area_percent:
                defect_types["затёк"] = round(flow_percent, 2)
                total_defect_area += flow_percent
                
                for i, flow in enumerate(paint_flows):
                    # Обводим затёк
                    cv2.drawContours(vis_img, [flow['contour']], -1, (0, 0, 255), 3)
                    # Рисуем стрелку направления
                    self._draw_arrow(vis_img, flow['center'], flow['direction'], (0, 0, 255))
                    
                    area_percent = round((cv2.contourArea(flow['contour']) / total_pixels) * 100, 2)
                    defects_detail.append({
                        "type": "затёк",
                        "id": i + 1,
                        "area_percent": area_percent,
                        "thickness": flow['thickness'],
                        "location": flow['center'],
                        "description": f"Затёк краски толщиной {flow['thickness']:.1f}px, площадь {area_percent:.2f}%"
                    })
        
        # 5. ДЕТЕКЦИЯ НЕОДНОРОДНОСТИ ЦВЕТА (Color Inhomogeneity)
        color_inhom = self._detect_color_inhomogeneity(img_rgb, gray_norm)
        if color_inhom:
            inhom_area = sum([cv2.contourArea(i['contour']) for i in color_inhom])
            inhom_percent = (inhom_area / total_pixels) * 100
            
            if inhom_percent >= self.detection_min_area_percent * 1.5:  # Порог для неоднородности
                defect_types["неоднородность цвета"] = round(inhom_percent, 2)
                total_defect_area += inhom_percent * 0.7
                
                for i, inh in enumerate(color_inhom):
                    # Обводим зону неоднородности
                    cv2.drawContours(vis_img, [inh['contour']], -1, (0, 0, 255), 2)
                    
                    area_percent = round((cv2.contourArea(inh['contour']) / total_pixels) * 100, 2)
                    defects_detail.append({
                        "type": "неоднородность цвета",
                        "id": i + 1,
                        "area_percent": area_percent,
                        "color_variance": inh['variance'],
                        "location": inh['center'],
                        "description": f"Неоднородность цвета (дисперсия {inh['variance']:.1f}), площадь {area_percent:.2f}%"
                    })
        
        # Сохраняем визуализацию
        visualization_path = self._save_visualization(vis_img, image_path)
        
        # Итоговое решение - только если общая площадь >= 2.5% (финальный порог)
        # Все обнаруженные дефекты попадают в defects_detail для детального отчета
        has_defect = len(defects_detail) > 0 and total_defect_area >= self.final_decision_threshold
        
        return {
            "has_defect": has_defect,
            "defect_types": defect_types,
            "defect_area_percent": round(total_defect_area, 2),
            "defects_detail": defects_detail,
            "visualization_path": visualization_path
        }
    
    def _detect_scratches(self, gray: np.ndarray, diagonal: float) -> List[Dict]:
        """Обнаружение царапин через анализ линейных структур"""
        scratches = []
        
        # Применяем детектор краев Canny
        edges = cv2.Canny(gray, 50, 150)
        
        # Используем HoughLinesP для обнаружения прямых линий (царапин)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=int(diagonal * 0.1),
                                minLineLength=int(diagonal * self.scratch_min_length_ratio),
                                maxLineGap=20)
        
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                length = np.sqrt((x2-x1)**2 + (y2-y1)**2)
                
                if length >= diagonal * self.scratch_min_length_ratio:
                    # Создаем контур царапины
                    contour = np.array([[x1, y1], [x2, y2], [x2, y2+3], [x1, y1+3]])
                    center = ((x1 + x2) / 2, (y1 + y2) / 2)
                    direction = np.arctan2(y2 - y1, x2 - x1)
                    
                    scratches.append({
                        'contour': contour,
                        'center': center,
                        'length': length,
                        'direction': direction,
                        'area': 0
                    })
        
        return scratches
    
    def _detect_deformations(self, gray: np.ndarray, mean_int: float, std_int: float) -> List[Dict]:
        """Обнаружение деформаций и впадин"""
        deformations = []
        h, w = gray.shape
        
        # Ищем области значительно темнее среднего (впадины)
        threshold = mean_int - 2.0 * std_int
        mask = (gray < threshold).astype(np.uint8) * 255
        
        # Морфологическая обработка
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        
        contours_result = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = contours_result[0] if len(contours_result) == 2 else contours_result[1]
        min_area = h * w * self.deformation_min_area_ratio
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= min_area:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    # Вычисляем глубину (разница яркости)
                    mask_roi = np.zeros_like(gray)
                    cv2.drawContours(mask_roi, [contour], -1, 255, -1)
                    mean_defect = np.mean(gray[mask_roi > 0])
                    depth = mean_int - mean_defect
                    
                    deformations.append({
                        'contour': contour,
                        'center': (cx, cy),
                        'area': (area / (h * w)) * 100,
                        'depth': depth
                    })
        
        return deformations
    
    def _detect_paint_skips(self, gray: np.ndarray, mean_int: float, std_int: float) -> List[Dict]:
        """Обнаружение пропусков покрытия"""
        skips = []
        h, w = gray.shape
        
        # Ищем очень темные области (пропуски)
        threshold = mean_int - 2.5 * std_int
        mask = (gray < max(0, threshold)).astype(np.uint8) * 255
        
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((10, 10), np.uint8))
        
        contours_result = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = contours_result[0] if len(contours_result) == 2 else contours_result[1]
        min_area = h * w * self.min_contour_area_ratio
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= min_area:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    mask_roi = np.zeros_like(gray)
                    cv2.drawContours(mask_roi, [contour], -1, 255, -1)
                    mean_skip = np.mean(gray[mask_roi > 0])
                    intensity_diff = mean_int - mean_skip
                    
                    skips.append({
                        'contour': contour,
                        'center': (cx, cy),
                        'area': (area / (h * w)) * 100,
                        'intensity_diff': intensity_diff
                    })
        
        return skips
    
    def _detect_paint_flows(self, gray: np.ndarray, mean_int: float, std_int: float) -> List[Dict]:
        """Обнаружение затёков краски"""
        flows = []
        h, w = gray.shape
        
        # Ищем очень яркие области (затёки)
        threshold = mean_int + 2.0 * std_int
        mask = (gray > min(255, threshold)).astype(np.uint8) * 255
        
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((12, 12), np.uint8))
        
        contours_result = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = contours_result[0] if len(contours_result) == 2 else contours_result[1]
        min_area = h * w * self.min_contour_area_ratio
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= min_area:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    # Вычисляем толщину затёка
                    thickness = np.sqrt(area / np.pi) * 2
                    
                    # Направление (по форме контура)
                    if len(contour) > 5:
                        ellipse = cv2.fitEllipse(contour)
                        angle = ellipse[2]
                    else:
                        angle = 0
                    
                    flows.append({
                        'contour': contour,
                        'center': (cx, cy),
                        'area': (area / (h * w)) * 100,
                        'thickness': thickness,
                        'direction': np.deg2rad(angle)
                    })
        
        return flows
    
    def _detect_color_inhomogeneity(self, img_rgb: np.ndarray, gray: np.ndarray) -> List[Dict]:
        """Обнаружение неоднородности цвета"""
        inhom = []
        h, w = gray.shape
        
        # Вычисляем стандартное отклонение в локальных областях
        kernel_size = min(31, max(7, min(h, w) // 15))
        if kernel_size % 2 == 0:
            kernel_size += 1
        
        blurred = cv2.GaussianBlur(img_rgb, (kernel_size, kernel_size), 0)
        diff = cv2.absdiff(img_rgb, blurred)
        diff_gray = cv2.cvtColor(diff, cv2.COLOR_RGB2GRAY)
        
        # Вычисляем локальную дисперсию
        mean, stddev = cv2.meanStdDev(diff_gray)
        threshold = mean[0] + 2.0 * stddev[0]
        
        mask = (diff_gray > threshold).astype(np.uint8) * 255
        
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        
        contours_result = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = contours_result[0] if len(contours_result) == 2 else contours_result[1]
        min_area = h * w * self.min_contour_area_ratio * 1.5
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= min_area:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    mask_roi = np.zeros_like(diff_gray)
                    cv2.drawContours(mask_roi, [contour], -1, 255, -1)
                    variance = np.var(diff_gray[mask_roi > 0])
                    
                    inhom.append({
                        'contour': contour,
                        'center': (cx, cy),
                        'area': (area / (h * w)) * 100,
                        'variance': variance
                    })
        
        return inhom
    
    def _draw_arrow(self, img: np.ndarray, center: Tuple[float, float], 
                   direction: float, color: Tuple[int, int, int], length: int = 30):
        """Рисует стрелку на изображении"""
        cx, cy = int(center[0]), int(center[1])
        end_x = int(cx + length * np.cos(direction))
        end_y = int(cy + length * np.sin(direction))
        
        cv2.arrowedLine(img, (cx, cy), (end_x, end_y), color, 2, tipLength=0.3)
    
    def _save_visualization(self, vis_img: np.ndarray, original_path: str) -> str:
        """Сохраняет визуализацию дефектов"""
        try:
            base_name = os.path.basename(original_path)
            name, ext = os.path.splitext(base_name)
            vis_dir = os.path.join(os.path.dirname(original_path), "visualizations")
            os.makedirs(vis_dir, exist_ok=True)
            
            vis_filename = f"{name}_annotated{ext}"
            vis_path = os.path.join(vis_dir, vis_filename)
            
            # Проверяем наличие не-ASCII символов в пути
            if any(ord(c) > 127 for c in vis_path):
                # Используем cv2.imencode для сохранения файлов с Unicode путями
                ext_lower = ext.lower()
                if ext_lower in ['.jpg', '.jpeg']:
                    encode_params = [cv2.IMWRITE_JPEG_QUALITY, 95]
                elif ext_lower == '.png':
                    encode_params = [cv2.IMWRITE_PNG_COMPRESSION, 9]
                else:
                    encode_params = []
                
                success, encoded_img = cv2.imencode(ext, vis_img, encode_params)
                if success:
                    with open(vis_path, 'wb') as f:
                        f.write(encoded_img.tobytes())
                else:
                    raise ValueError(f"Не удалось закодировать изображение для сохранения")
            else:
                # Обычное сохранение для ASCII путей
                success = cv2.imwrite(vis_path, vis_img)
                if not success:
                    raise ValueError(f"Не удалось сохранить визуализацию в {vis_path}")
            
            return vis_path
        except Exception as e:
            print(f"Ошибка сохранения визуализации: {e}")
            import traceback
            traceback.print_exc()
            return None


# Глобальный экземпляр анализатора
analyzer = PaintDefectAnalyzer()

# Загружаем сохраненные пороги если они есть
try:
    from ml_model.trainer import ModelTrainer
    import json
    import os
    
    thresholds_file = os.path.join("ml_model", "training_data", "thresholds.json")
    if os.path.exists(thresholds_file):
        with open(thresholds_file, 'r', encoding='utf-8') as f:
            thresholds = json.load(f)
        
        analyzer.detection_min_area_percent = thresholds.get("detection_min_area_percent", 0.3)
        analyzer.final_decision_threshold = thresholds.get("final_decision_threshold", 2.5)
        analyzer.min_contour_area_ratio = thresholds.get("min_contour_area_ratio", 0.001)
        analyzer.scratch_min_length_ratio = thresholds.get("scratch_min_length_ratio", 0.015)
        analyzer.deformation_min_area_ratio = thresholds.get("deformation_min_area_ratio", 0.003)
        
        print(f"Загружены сохраненные пороги из {thresholds_file}")
except Exception as e:
    # Пороги по умолчанию уже установлены
    pass
