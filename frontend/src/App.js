import React, { useState, useEffect } from 'react';
import './App.css';
import Dashboard from './components/Dashboard';
import ImageUpload from './components/ImageUpload';
import ImageList from './components/ImageList';
import StatsCards from './components/StatsCards';
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [stats, setStats] = useState({
    total_images: 0,
    total_defects: 0,
    today_images: 0,
    daily_defects: []
  });
  const [images, setImages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Ошибка загрузки статистики:', error);
    }
  };

  // Делаем fetchStats доступной глобально для компонентов
  useEffect(() => {
    window.fetchStats = fetchStats;
    return () => {
      delete window.fetchStats;
    };
  }, []);

  const fetchImages = async (page = 1) => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE_URL}/api/images`, {
        params: { page, page_size: 20 }
      });
      setImages(response.data.images);
      const total = response.data.total;
      setTotalPages(Math.ceil(total / 20));
      setCurrentPage(page);
    } catch (error) {
      console.error('Ошибка загрузки изображений:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
    fetchImages();
  }, []);

  const handleImageUploaded = () => {
    // Обновляем статистику и список изображений после загрузки
    // Обновляем на первую страницу где должны быть новые изображения
    fetchStats();
    fetchImages(1);
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Система контроля качества прокрашивания</h1>
      </header>
      
      <main className="App-main">
        <div className="container">
          {/* Компонент загрузки изображений */}
          <section className="upload-section">
            <ImageUpload onUpload={handleImageUploaded} apiBaseUrl={API_BASE_URL} />
          </section>

          {/* Карточки со статистикой */}
          <StatsCards stats={stats} />

          {/* График дефектов по дням */}
          <Dashboard stats={stats} />

          {/* Список изображений */}
          <ImageList
            images={images}
            loading={loading}
            currentPage={currentPage}
            totalPages={totalPages}
            onPageChange={fetchImages}
            apiBaseUrl={API_BASE_URL}
          />
        </div>
      </main>
    </div>
  );
}

export default App;

