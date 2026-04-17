import axios from 'axios';

// Тільки базова адреса
const API_URL = 'http://localhost:8000/api/v1';

export const registerUser = async (userData) => {
    // Тепер шлях буде правильним: http://localhost:8000/api/v1/users/register
    return await axios.post(`${API_URL}/register`, userData);
};

export const loginUser = async (username, password) => {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);
    
    // Шлях має бути точно як у main.py: /login
    return await axios.post(`${API_URL}/login`, params, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
};  