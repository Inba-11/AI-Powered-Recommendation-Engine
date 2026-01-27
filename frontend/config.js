// API Configuration for different environments
const API_URL = window.location.hostname.includes('localhost')
    ? 'http://localhost:8000'  // Local development
    : window.location.hostname.includes('render')
        ? 'https://nextwatch-api.onrender.com'  // Render production
        : 'http://localhost:8000';  // Fallback

console.log('API URL:', API_URL);
