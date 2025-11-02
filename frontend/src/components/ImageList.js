import React, { useState } from 'react';
import './ImageList.css';
import ImageDetail from './ImageDetail';

function ImageList({ images, loading, currentPage, totalPages, onPageChange, apiBaseUrl }) {
  const [selectedImage, setSelectedImage] = useState(null);
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('ru-RU', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getStatusBadge = (image) => {
    if (image.status === 'ok') {
      return <span className="badge badge-success">Без дефектов</span>;
    }
    
    const defectTypes = Object.entries(image.defect_types)
      .map(([type, percent]) => `${type}: ${percent}%`)
      .join(', ');
    
    return <span className="badge badge-defect">{defectTypes}</span>;
  };

  if (loading && images.length === 0) {
    return (
      <div className="image-list-container">
        <h2 className="section-title">История проверок</h2>
        <div className="loading">Загрузка...</div>
      </div>
    );
  }

  return (
    <div className="image-list-container">
      <h2 className="section-title">История проверок</h2>
      
      {images.length === 0 ? (
        <div className="no-images">
          <p>Изображений пока нет. Загрузите первое изображение для анализа.</p>
        </div>
      ) : (
        <>
          <div className="images-grid">
            {images.map((image) => (
              <div 
                key={image.id} 
                className="image-card"
                onClick={() => setSelectedImage(image)}
                style={{ cursor: 'pointer' }}
              >
                <div className="image-thumbnail">
                  {image.status === 'defect' && image.visualization_path ? (
                    <img
                      src={`${apiBaseUrl}/api/images/${image.id}/visualization`}
                      alt={image.filename}
                      onError={(e) => {
                        e.target.src = `${apiBaseUrl}/api/images/${image.id}/file`;
                      }}
                    />
                  ) : (
                    <img
                      src={`${apiBaseUrl}/api/images/${image.id}/file`}
                      alt={image.filename}
                      onError={(e) => {
                        e.target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="200" height="200"%3E%3Crect fill="%23ddd" width="200" height="200"/%3E%3Ctext fill="%23999" font-family="sans-serif" font-size="14" x="50%25" y="50%25" text-anchor="middle" dy=".3em"%3EИзображение не найдено%3C/text%3E%3C/svg%3E';
                      }}
                    />
                  )}
                  {image.status === 'defect' && (
                    <div className="image-badge-overlay">
                      <span className="defect-badge">Дефекты обнаружены</span>
                    </div>
                  )}
                </div>
                <div className="image-info">
                  <h4 className="image-filename" title={image.filename}>
                    {image.filename}
                  </h4>
                  <p className="image-date">{formatDate(image.upload_timestamp)}</p>
                  <div className="image-status">
                    {getStatusBadge(image)}
                  </div>
                  {image.defect_area_percent > 0 && (
                    <p className="image-defect-area">
                      Площадь дефектов: {image.defect_area_percent}%
                    </p>
                  )}
                  {image.defects_detail && image.defects_detail.length > 0 && (
                    <p className="image-defects-count">
                      Найдено дефектов: {image.defects_detail.length}
                    </p>
                  )}
                  <p className="image-click-hint">Нажмите для детального просмотра</p>
                </div>
              </div>
            ))}
          </div>

          {/* Пагинация */}
          {totalPages > 1 && (
            <div className="pagination">
              <button
                className="pagination-btn"
                onClick={() => onPageChange(currentPage - 1)}
                disabled={currentPage === 1}
              >
                Назад
              </button>
              <span className="pagination-info">
                Страница {currentPage} из {totalPages}
              </span>
              <button
                className="pagination-btn"
                onClick={() => onPageChange(currentPage + 1)}
                disabled={currentPage === totalPages}
              >
                Вперёд
              </button>
            </div>
          )}
        </>
      )}

      {selectedImage && (
        <ImageDetail
          image={selectedImage}
          apiBaseUrl={apiBaseUrl}
          onClose={() => {
            setSelectedImage(null);
            if (onPageChange) {
              onPageChange(currentPage); // Обновляем список после закрытия
            }
          }}
          onUpdate={onPageChange ? () => {
            // Обновляем список и статистику
            onPageChange(1); // Переходим на первую страницу чтобы увидеть обновление
            if (window.fetchStats) {
              window.fetchStats();
            }
          } : undefined}
        />
      )}
    </div>
  );
}

export default ImageList;

