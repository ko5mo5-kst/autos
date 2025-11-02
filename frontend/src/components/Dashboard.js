import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';
import './Dashboard.css';

function Dashboard({ stats }) {
  // Форматируем данные для графика
  const chartData = stats.daily_defects.map(item => ({
    date: new Date(item.date).toLocaleDateString('ru-RU', { 
      day: 'numeric', 
      month: 'short' 
    }),
    count: item.count
  }));

  return (
    <div className="dashboard-container">
      <h2 className="section-title">Количество дефектов по дням</h2>
      <div className="chart-wrapper">
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="date" 
                tick={{ fontSize: 12 }}
                angle={-45}
                textAnchor="end"
                height={80}
              />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: '#fff', 
                  border: '1px solid #ccc',
                  borderRadius: '4px'
                }}
                labelFormatter={(value) => `Дата: ${value}`}
                formatter={(value) => [`${value} дефектов`, 'Количество']}
              />
              <Bar dataKey="count" fill="#667eea" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="no-data">
            <p>Нет данных для отображения</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default Dashboard;

