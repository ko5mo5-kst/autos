import React, { useState } from 'react';
import axios from 'axios';
import './ImageDetail.css';

function ImageDetail({ image, apiBaseUrl, onClose, onUpdate }) {
  const [showVisualization, setShowVisualization] = useState(true);
  const [feedbackSending, setFeedbackSending] = useState(false);
  const [feedbackMessage, setFeedbackMessage] = useState(null);
  const [selectedDefects, setSelectedDefects] = useState([]);
  const [removedDefects, setRemovedDefects] = useState([]);
  const [imageSize, setImageSize] = useState({ width: 800, height: 600 });

  if (!image) return null;

  const defectsDetail = image.defects_detail || [];
  // Фильтруем дефекты, исключая удаленные
  const visibleDefects = defectsDetail.filter((defect, index) => 
    !removedDefects.includes(index)
  );

  const handleDefectClick = (defectIndex) => {
    if (selectedDefects.includes(defectIndex)) {
      // Убираем из выбранных
      setSelectedDefects(selectedDefects.filter(i => i !== defectIndex));
    } else {
      // Добавляем в выбранные
      setSelectedDefects([...selectedDefects, defectIndex]);
    }
  };

  const handleConfirmRemoval = async () => {
    if (selectedDefects.length === 0) {
      setFeedbackMessage({ type: 'error', text: 'Выберите дефекты для удаления' });
      return;
    }

    if (!window.confirm(`Удалить ${selectedDefects.length} выбранных дефектов? Они будут помечены как ложные срабатывания.`)) {
      return;
    }

    setFeedbackSending(true);
    setFeedbackMessage(null);

    try {
      // Отправляем обратную связь для каждого выбранного дефекта
      const promises = selectedDefects.map(defectIndex => {
        const defect = defectsDetail[defectIndex];
        return axios.post(`${apiBaseUrl}/api/feedback`, {
          image_id: image.id,
          defect_id: defect.id || defectIndex + 1,
          feedback_type: 'false_positive',
          defect_type: defect.type,
          location: defect.location,
          area_percent: defect.area_percent,
          notes: `Пользователь отметил дефект "${defect.type}" как ложное срабатывание`
        });
      });

      await Promise.all(promises);

      // Удаляем дефекты из визуализации
      setRemovedDefects([...removedDefects, ...selectedDefects]);
      setSelectedDefects([]);
      
      setFeedbackMessage({ 
        type: 'success', 
        text: `Удалено ${selectedDefects.length} дефектов. Визуализация обновлена.` 
      });
      
      // Обновляем данные для пересчета статуса
      if (onUpdate) {
        setTimeout(() => {
          onUpdate();
        }, 1500);
      }
    } catch (error) {
      setFeedbackMessage({ 
        type: 'error', 
        text: error.response?.data?.detail || 'Ошибка отправки обратной связи' 
      });
    } finally {
      setFeedbackSending(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };

  const hasVisualization = image.visualization_path && image.status === 'defect';

  return (
    <div className="image-detail-overlay" onClick={onClose}>
      <div className="image-detail-modal" onClick={(e) => e.stopPropagation()}>
        <button className="close-btn" onClick={onClose}>×</button>
        
        <div className="detail-header">
          <h2>Детальный отчет по анализу</h2>
          <p className="detail-filename">{image.filename}</p>
          <p className="detail-date">Дата анализа: {formatDate(image.upload_timestamp)}</p>
          
          {image.status === 'defect' && visibleDefects.length > 0 && (
            <div className="feedback-buttons">
              <p className="feedback-hint">
                Нажмите на красные дефекты на изображении, чтобы выбрать их для удаления, затем нажмите "Подтвердить удаление"
              </p>
              {selectedDefects.length > 0 && (
                <button 
                  className="btn-confirm-removal"
                  onClick={handleConfirmRemoval}
                  disabled={feedbackSending}
                >
                  {feedbackSending ? 'Обработка...' : `Подтвердить удаление (${selectedDefects.length})`}
                </button>
              )}
            </div>
          )}
        </div>

        <div className="detail-content">
          <div className="detail-images">
            <div className="image-section">
              <div className="image-toggle">
                <button 
                  className={!showVisualization ? 'active' : ''}
                  onClick={() => setShowVisualization(false)}
                >
                  Оригинал
                </button>
                {hasVisualization && (
                  <button 
                    className={showVisualization ? 'active' : ''}
                    onClick={() => setShowVisualization(true)}
                  >
                    С дефектами
                  </button>
                )}
              </div>
              
              <div className="detail-image-wrapper" style={{ position: 'relative' }}>
                <img
                  src={
                    showVisualization && hasVisualization
                      ? `${apiBaseUrl}/api/images/${image.id}/visualization`
                      : `${apiBaseUrl}/api/images/${image.id}/file`
                  }
                  alt={image.filename}
                  className="detail-image"
                  onLoad={(e) => {
                    // Сохраняем реальный размер изображения
                    setImageSize({
                      width: e.target.naturalWidth || 800,
                      height: e.target.naturalHeight || 600
                    });
                  }}
                  onClick={(e) => {
                    if (!showVisualization || !hasVisualization || visibleDefects.length === 0) return;
                    
                    const rect = e.currentTarget.getBoundingClientRect();
                    const clickX = e.clientX - rect.left;
                    const clickY = e.clientY - rect.top;
                    const imgWidth = e.currentTarget.offsetWidth;
                    const imgHeight = e.currentTarget.offsetHeight;
                    
                    // Нормализуем координаты относительно реального размера изображения
                    const scaleX = imgWidth / (e.currentTarget.naturalWidth || imgWidth);
                    const scaleY = imgHeight / (e.currentTarget.naturalHeight || imgHeight);
                    
                    // Ищем ближайший дефект
                    let minDist = Infinity;
                    let nearestDefectIndex = -1;
                    
                    visibleDefects.forEach((defect) => {
                      const originalIndex = defectsDetail.findIndex(d => d === defect);
                      if (originalIndex === -1) return;
                      
                      const location = defect.location || [0, 0];
                      const defectX = location[0] * scaleX;
                      const defectY = location[1] * scaleY;
                      
                      const dist = Math.sqrt(
                        Math.pow(clickX - defectX, 2) + 
                        Math.pow(clickY - defectY, 2)
                      );
                      
                      // Учитываем размер дефекта (радиус примерно 50px или больше для больших дефектов)
                      const defectRadius = Math.max(30, Math.sqrt((defect.area_percent || 0) * imgWidth * imgHeight / 100 / Math.PI)) * scaleX;
                      
                      if (dist <= defectRadius && dist < minDist) {
                        minDist = dist;
                        nearestDefectIndex = originalIndex;
                      }
                    });
                    
                    if (nearestDefectIndex !== -1) {
                      handleDefectClick(nearestDefectIndex);
                    }
                  }}
                  style={{ cursor: showVisualization && hasVisualization && visibleDefects.length > 0 ? 'crosshair' : 'default' }}
                  title={showVisualization && hasVisualization && visibleDefects.length > 0 ? 'Нажмите на красные дефекты для выбора' : ''}
                />
                
                {/* Визуальные маркеры выбранных дефектов */}
                {showVisualization && hasVisualization && selectedDefects.length > 0 && (
                  <div 
                    className="selected-defects-overlay"
                    style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}
                  >
                    {selectedDefects.map(defectIndex => {
                      const defect = defectsDetail[defectIndex];
                      const location = defect.location || [0, 0];
                      
                      // Получаем элемент изображения для расчета масштаба
                      return (
                        <div
                          key={defectIndex}
                          className="defect-marker selected"
                          style={{
                            position: 'absolute',
                            left: `calc(${(location[0] / imageSize.width) * 100}% - 15px)`,
                            top: `calc(${(location[1] / imageSize.height) * 100}% - 15px)`,
                            pointerEvents: 'auto',
                            cursor: 'pointer'
                          }}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDefectClick(defectIndex);
                          }}
                          title="Нажмите для снятия выделения"
                        >
                          ✓
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            <div className="detail-stats">
              <div className="stat-item">
                <span className="stat-label">Статус:</span>
                <span className={`stat-value ${image.status === 'ok' ? 'ok' : 'defect'}`}>
                  {image.status === 'ok' ? 'Без дефектов' : 'Обнаружены дефекты'}
                </span>
              </div>
              
              {image.defect_area_percent > 0 && (
                <div className="stat-item">
                  <span className="stat-label">Общая площадь дефектов:</span>
                  <span className="stat-value">{image.defect_area_percent}%</span>
                </div>
              )}

              {Object.keys(image.defect_types || {}).length > 0 && (
                <div className="stat-item">
                  <span className="stat-label">Типы дефектов:</span>
                  <div className="defect-types-list">
                    {Object.entries(image.defect_types).map(([type, percent]) => (
                      <span key={type} className="defect-type-tag">
                        {type}: {percent}%
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {defectsDetail.length > 0 && (
                <div className="stat-item full-width">
                  <span className="stat-label">Количество найденных дефектов:</span>
                  <span className="stat-value">{defectsDetail.length} {removedDefects.length > 0 && `(${removedDefects.length} удалено)`}</span>
                </div>
              )}
            </div>
          </div>

          {visibleDefects.length > 0 && (
            <div className="defects-detail-section">
              <h3>Детальное описание дефектов</h3>
              {removedDefects.length > 0 && (
                <p className="removed-info">Удалено дефектов: {removedDefects.length}</p>
              )}
              <div className="defects-list">
                {visibleDefects.map((defect, visibleIndex) => {
                  const originalIndex = defectsDetail.findIndex(d => d === defect);
                  const isSelected = selectedDefects.includes(originalIndex);
                  
                  return (
                    <div 
                      key={originalIndex} 
                      className={`defect-item ${isSelected ? 'selected' : ''}`}
                      onClick={() => handleDefectClick(originalIndex)}
                      style={{ cursor: 'pointer' }}
                    >
                      <div className="defect-header">
                        <span className="defect-number">Дефект #{defect.id || originalIndex + 1}</span>
                        <span className={`defect-type-badge defect-${defect.type?.replace(/\s/g, '-')}`}>
                          {defect.type}
                        </span>
                        {isSelected && (
                          <span className="selected-badge">✓ Выбран для удаления</span>
                        )}
                      </div>
                    <div className="defect-description">
                      <p>{defect.description}</p>
                    </div>
                    <div className="defect-params">
                      <div className="param-item">
                        <span className="param-label">Площадь:</span>
                        <span className="param-value">{defect.area_percent}%</span>
                      </div>
                      {defect.length_px && (
                        <div className="param-item">
                          <span className="param-label">Длина:</span>
                          <span className="param-value">{defect.length_px.toFixed(0)} px</span>
                        </div>
                      )}
                      {defect.depth && (
                        <div className="param-item">
                          <span className="param-label">Глубина:</span>
                          <span className="param-value">{defect.depth.toFixed(1)}</span>
                        </div>
                      )}
                      {defect.thickness && (
                        <div className="param-item">
                          <span className="param-label">Толщина:</span>
                          <span className="param-value">{defect.thickness.toFixed(1)} px</span>
                        </div>
                      )}
                      {defect.location && (
                        <div className="param-item">
                          <span className="param-label">Расположение:</span>
                          <span className="param-value">
                            ({Math.round(defect.location[0])}, {Math.round(defect.location[1])})
                          </span>
                        </div>
                      )}
                    </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {visibleDefects.length === 0 && defectsDetail.length > 0 && (
            <div className="no-defects-message">
              <div className="success-icon">✓</div>
              <p>Все дефекты были удалены из визуализации. Они помечены как ложные срабатывания и больше не будут появляться при будущих проверках.</p>
            </div>
          )}

          {defectsDetail.length === 0 && image.status === 'ok' && (
            <div className="no-defects-message">
              <div className="success-icon">✓</div>
              <p>Дефектов не обнаружено. Изображение соответствует стандартам качества.</p>
            </div>
          )}

          {feedbackMessage && (
            <div className={`feedback-message ${feedbackMessage.type}`}>
              <p>{feedbackMessage.text}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ImageDetail;

