import React from 'react';
import './StatsCards.css';

function StatsCards({ stats }) {
  return (
    <div className="stats-cards">
      <div className="stat-card">
        <div className="stat-icon total">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
            <line x1="9" y1="3" x2="9" y2="21"></line>
          </svg>
        </div>
        <div className="stat-content">
          <h3>Всего проанализировано</h3>
          <p className="stat-value">{stats.total_images}</p>
        </div>
      </div>

      <div className="stat-card">
        <div className="stat-icon defects">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
        </div>
        <div className="stat-content">
          <h3>Всего выявлено дефектов</h3>
          <p className="stat-value">{stats.total_defects}</p>
        </div>
      </div>

      <div className="stat-card">
        <div className="stat-icon today">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10"></circle>
            <polyline points="12 6 12 12 16 14"></polyline>
          </svg>
        </div>
        <div className="stat-content">
          <h3>Изображений за сегодня</h3>
          <p className="stat-value">{stats.today_images}</p>
        </div>
      </div>
    </div>
  );
}

export default StatsCards;

