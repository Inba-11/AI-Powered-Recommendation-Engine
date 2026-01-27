# Hybrid Movie Recommender - React Frontend

A modern, responsive React frontend for the Hybrid Movie Recommendation System.

## 🎯 Features

- **Real-time Recommendations**: WebSocket connection for live updates
- **Interactive Rating System**: Rate movies with star ratings
- **Advanced Filters**: Control recommendation count, diversity, and exclusions
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Beautiful UI**: Modern gradient design with smooth animations
- **Genre Display**: Shows movie genres with visual tags
- **Confidence Indicators**: Visual confidence bars for predictions
- **Hover Effects**: Interactive movie cards with smooth transitions

## 🚀 Quick Start

### Prerequisites

- Node.js 16+ installed
- Backend API running on `http://localhost:8000`

### Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

The app will open at `http://localhost:3000`

## 🔧 Configuration

### API Configuration

The frontend is configured to connect to the backend API at `http://localhost:8000`. If your API is running on a different port, update the `API_BASE_URL` in `src/App.js`:

```javascript
const API_BASE_URL = 'http://localhost:YOUR_PORT';
```

### WebSocket Connection

The app automatically connects to the WebSocket endpoint for real-time updates:

```javascript
ws://localhost:8000/ws/recommendations/{userId}
```

## 📱 Components

### MovieCard
- Displays movie information with poster, title, genres
- Shows predicted rating and confidence
- Interactive rating and details buttons
- Smooth hover animations

### RatingModal
- Interactive 5-star rating system
- Modal overlay with backdrop blur
- Immediate feedback on rating selection

### FilterPanel
- Number of recommendations slider
- Diversity control (0.0 - 1.0)
- Exclude rated movies checkbox
- Real-time filter updates

## 🎨 Styling

The app uses inline styles for simplicity and includes:

- **Gradient Backgrounds**: Beautiful purple-blue gradients
- **Smooth Animations**: CSS transitions for all interactions
- **Responsive Grid**: Auto-adjusting movie card layout
- **Modern Typography**: Clean, readable font stack
- **Custom Scrollbars**: Styled scrollbars for better UX

## 📊 Real-time Features

### WebSocket Integration
- Automatic connection on user change
- Real-time recommendation updates
- Live rating submission feedback
- Connection status handling

### Supported WebSocket Messages
```javascript
// Rate a movie
{
  "action": "rate",
  "movie_id": 123,
  "rating": 4.5
}

// Refresh recommendations
{
  "action": "refresh",
  "count": 10
}
```

## 🔍 Error Handling

The app includes comprehensive error handling:

- **API Errors**: Displays user-friendly error messages
- **WebSocket Errors**: Graceful fallback to HTTP requests
- **Loading States**: Visual loading indicators
- **Network Issues**: Retry mechanisms and error recovery

## 📱 Responsive Design

### Breakpoints
- **Desktop**: 1200px+ (300px sidebar + main content)
- **Tablet**: 768px-1200px (250px sidebar + main content)
- **Mobile**: <768px (stacked layout)
- **Small Mobile**: <480px (single column)

### Mobile Optimizations
- Touch-friendly button sizes
- Optimized modal sizing
- Simplified navigation
- Reduced animation complexity

## 🛠️ Development

### Available Scripts

```bash
# Start development server
npm start

# Build for production
npm run build

# Run tests
npm test

# Eject configuration (not recommended)
npm run eject
```

### Code Structure

```
src/
├── App.js          # Main application component
├── index.js        # React DOM entry point
└── components/     # Individual components (if extracted)
```

## 🚀 Production Build

```bash
# Create optimized production build
npm run build

# Serve static files (requires serve package)
npx serve -s build
```

## 🔧 Customization

### Adding New Features

1. **New Filters**: Add to `filters` state object
2. **Additional Movie Data**: Extend `MovieCard` component
3. **New API Endpoints**: Add to axios configuration
4. **Custom Styling**: Modify inline styles or add CSS modules

### Theme Customization

Update the gradient colors in the header and movie cards:

```javascript
background: 'linear-gradient(135deg, #YOUR_COLOR_1 0%, #YOUR_COLOR_2 100%)'
```

## 📈 Performance

### Optimizations Included
- **React.memo**: Prevents unnecessary re-renders
- **useCallback**: Optimizes function references
- **Lazy Loading**: Images load on demand
- **Debounced Updates**: Prevents excessive API calls

### Performance Tips
- Use React DevTools Profiler to identify bottlenecks
- Implement virtual scrolling for large movie lists
- Add image lazy loading for better initial load times
- Consider code splitting for larger applications

## 🐛 Troubleshooting

### Common Issues

1. **CORS Errors**: Ensure backend allows frontend origin
2. **WebSocket Connection Failed**: Check backend WebSocket endpoint
3. **API Not Found**: Verify backend is running on correct port
4. **Slow Loading**: Check network tab for API response times

### Debug Mode

Enable debug logging by adding to `App.js`:

```javascript
const DEBUG = true;
if (DEBUG) console.log('Debug info:', data);
```

## 🎯 Future Enhancements

- **User Authentication**: Login/logout functionality
- **Movie Details Page**: Detailed movie information
- **Watchlist Feature**: Save movies for later
- **Social Features**: Share recommendations
- **Advanced Filters**: Genre, year, rating filters
- **Recommendation Explanations**: Detailed AI explanations
- **Offline Support**: PWA capabilities
- **Dark Mode**: Theme switching

This frontend provides a complete, production-ready interface for your hybrid movie recommendation system!