import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import '../styles/Auth.css';
import { loginUser, registerUser } from '../api/auth';

const Auth = () => {
    const navigate = useNavigate();
    const [isLogin, setIsLogin] = useState(true);
    const [formData, setFormData] = useState({
        username: '', 
        password: '', 
        email: '', 
        company_name: '', 
        first_name: '', 
        last_name: '', 
        phone: ''
    });

    const handleInputChange = (e) => {
        setFormData({ ...formData, [e.target.name]: e.target.value });
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            if (isLogin) {
                // Логіка входу
                const res = await loginUser(formData.username, formData.password);
                
                // Зберігаємо JWT токен у браузері
                localStorage.setItem('token', res.data.access_token);
                
                // Перенаправлення на головну сторінку
                navigate('/dashboard');
            } else {
                // Логіка реєстрації
                await registerUser(formData);
                alert('Реєстрація успішна! Тепер ви можете увійти.');
                setIsLogin(true); // Перемикаємо на форму входу
            }
        } catch (err) {
            // Виводимо повідомлення про помилку від сервера (наприклад, 422 або 401)
            const errorDetail = err.response?.data?.detail;
            alert(typeof errorDetail === 'string' ? errorDetail : 'Помилка авторизації. Перевірте дані.');
        }
    };

    return (
        <div className="auth-container">
            <div className="auth-card">
                <h2>{isLogin ? 'Вхід у систему' : 'Реєстрація ферми'}</h2>
                <p>Poultry Smart Management</p>
                
                <form onSubmit={handleSubmit}>
                    {!isLogin && (
                        <div className="registration-fields">
                            <div className="form-group">
                                <input 
                                    name="company_name" 
                                    placeholder="Назва фірми" 
                                    onChange={handleInputChange} 
                                    required 
                                />
                            </div>
                            <div className="form-group">
                                <input 
                                    name="first_name" 
                                    placeholder="Ім'я" 
                                    onChange={handleInputChange} 
                                    required 
                                />
                            </div>
                            <div className="form-group">
                                <input 
                                    name="last_name" 
                                    placeholder="Прізвище" 
                                    onChange={handleInputChange} 
                                    required 
                                />
                            </div>
                            <div className="form-group">
                                <input 
                                    name="phone" 
                                    placeholder="Номер телефону" 
                                    onChange={handleInputChange} 
                                    required 
                                />
                            </div>
                            <div className="form-group">
                                <input 
                                    name="email" 
                                    type="email" 
                                    placeholder="Email" 
                                    onChange={handleInputChange} 
                                    required 
                                />
                            </div>
                        </div>
                    )}
                    
                    <div className="form-group">
                        <input 
                            name="username" 
                            placeholder="Логін" 
                            onChange={handleInputChange} 
                            required 
                        />
                    </div>
                    <div className="form-group">
                        <input 
                            name="password" 
                            type="password" 
                            placeholder="Пароль" 
                            onChange={handleInputChange} 
                            required 
                        />
                    </div>

                    <button type="submit" className="auth-button">
                        {isLogin ? 'УВІЙТИ' : 'ЗАРЕЄСТРУВАТИСЯ'}
                    </button>
                </form>

                <span className="toggle-link" onClick={() => setIsLogin(!isLogin)}>
                    {isLogin ? 'Немає акаунту? Створіть новий' : 'Вже є акаунт? Увійдіть'}
                </span>
            </div>
        </div>
    );
};

export default Auth;