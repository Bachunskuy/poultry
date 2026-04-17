import React from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/Dashboard.css';

const Dashboard = () => {
    const navigate = useNavigate();

    const handleLogout = () => {
        // Очищаємо токен із пам'яті браузера
        localStorage.removeItem('token');
        // Перенаправляємо на сторінку логіна
        navigate('/');
    };

    return (
        <div className="dashboard-layout">
            {/* Бокова панель */}
            <aside className="sidebar">
                <div className="sidebar-logo">
                    POULTRY SMART
                </div>

                <nav className="sidebar-menu">
                    <div className="menu-item active">🏠 Пташники</div>
                    <div className="menu-item">📦 Управління ресурсами</div>
                    <div className="menu-item">📊 Звіти</div>
                    <div className="menu-item">👥 Керування працівниками</div>
                </nav>

                <button className="logout-button" onClick={handleLogout}>
                    Вихід
                </button>
            </aside>

            {/* Основний контент */}
            <main className="main-content">
                <h1>Вітаємо в системі!</h1>
                <p>Виберіть розділ зліва для початку роботи.</p>
                
                {/* Тут потім будуть твої графіки та таблиці */}
                <div style={{ marginTop: '30px', padding: '20px', border: '2px dashed #ccc', borderRadius: '10px' }}>
                    Місце для віджетів пташників...
                </div>
            </main>
        </div>
    );
};

export default Dashboard;