import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import './ImageUpload.css';

function ImageUpload({ onUpload, apiBaseUrl }) {
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;

    setUploading(true);
    setError(null);
    setMessage(null);

    try {
      // Загружаем файлы по очереди
      for (const file of acceptedFiles) {
        const formData = new FormData();
        formData.append('file', file);

        const response = await axios.post(
          `${apiBaseUrl}/api/upload`,
          formData,
          {
            headers: {
              'Content-Type': 'multipart/form-data',
            },
          }
        );

        if (response.data.status === 'defect') {
          const defectTypes = Object.entries(response.data.defect_types)
            .map(([type, percent]) => `${type}: ${percent}%`)
            .join(', ');
          setMessage(prev => `${prev ? prev + '\n' : ''}${file.name}: Обнаружены дефекты (${defectTypes})`);
        } else {
          setMessage(prev => `${prev ? prev + '\n' : ''}${file.name}: Дефектов не обнаружено`);
        }
      }

      // Вызываем callback для обновления списка с небольшой задержкой
      if (onUpload) {
        setTimeout(() => {
          onUpload();
        }, 500); // Небольшая задержка для завершения сохранения на сервере
      }
    } catch (err) {
      let errorMessage = 'Ошибка загрузки файла';
      
      if (err.response) {
        // Сервер вернул ошибку
        errorMessage = err.response.data?.detail || err.response.data?.message || errorMessage;
      } else if (err.request) {
        // Запрос был отправлен, но ответа не получено
        errorMessage = 'Сервер не отвечает. Проверьте, запущен ли backend на порту 8000';
      } else {
        // Ошибка при настройке запроса
        errorMessage = err.message || errorMessage;
      }
      
      setError(errorMessage);
      console.error('Ошибка загрузки:', err);
      if (err.response) {
        console.error('Детали ошибки:', err.response.data);
      }
    } finally {
      setUploading(false);
      // Очищаем сообщение через 5 секунд
      setTimeout(() => {
        setMessage(null);
        setError(null);
      }, 5000);
    }
  }, [apiBaseUrl, onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png']
    },
    multiple: true
  });

  return (
    <div className="upload-container">
      <h2 className="section-title">Загрузка изображений</h2>
      
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? 'active' : ''} ${uploading ? 'uploading' : ''}`}
      >
        <input {...getInputProps()} />
        <div className="dropzone-content">
          {uploading ? (
            <div className="upload-status">
              <div className="spinner"></div>
              <p>Обработка изображений...</p>
            </div>
          ) : (
            <>
              <svg
                width="48"
                height="48"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="17 8 12 3 7 8"></polyline>
                <line x1="12" y1="3" x2="12" y2="15"></line>
              </svg>
              <p className="dropzone-text">
                {isDragActive
                  ? 'Отпустите файлы здесь...'
                  : 'Перетащите изображения сюда или нажмите для выбора'}
              </p>
              <p className="dropzone-hint">Поддерживаются форматы: JPG, PNG</p>
            </>
          )}
        </div>
      </div>

      {message && (
        <div className="message success">
          <pre>{message}</pre>
        </div>
      )}

      {error && (
        <div className="message error">
          <p>{error}</p>
        </div>
      )}
    </div>
  );
}

export default ImageUpload;

