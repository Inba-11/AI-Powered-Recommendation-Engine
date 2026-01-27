import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

// Import components
import MovieCard from './components/MovieCard';
import RatingModal from './components/RatingModal';
import FilterPanel from './components/FilterPanel';
import LoadingSpinner from './components/LoadingSpinner';
import ErrorMessage from './components/ErrorMessage';
import Header from './components/Header';

// Configure axios
const API_BASE_URL = 'http://localhost:8000';
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// ============================================================================
// Main App
// ============================================================================

export default function App() {
  const [userId, setUserId] = useState(1);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedMovie, setSelectedMovie] = useState(null);
  const [ratingMovie, setRatingMovie] = useState(null);
  const [filters, setFilters] = useState({
    count: 10,
    diversity: 0.3,
    excludeRated: true,
  });
  const [ws, setWs] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');

  // Fetch recommendations
  const fetchRecommendations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.post('/recommendations', {
        user_id: userId,
        n_recommendations: filters.count,
        exclude_rated: filters.excludeRated,
        diversity_factor: filters.diversity,
      });
      setRecommendations(response.data);
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 
                          err.message || 
                          'Failed to fetch recommendations';
      setError(errorMessage);
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  }, [userId, filters]);

  // Connect to WebSocket for real-time updates
  useEffect(() => {
    const connectWebSocket = () => {
      try {
        const websocket = new WebSocket(`ws://localhost:8000/ws/recommendations/${userId}`);
        
        websocket.onopen = () => {
          console.log('WebSocket connected');
          setConnectionStatus('connected');
        };
        
        websocket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'initial' || data.type === 'update' || data.type === 'refresh') {
              setRecommendations(data.recommendations);
              setLoading(false);
            }
          } catch (err) {
            console.error('WebSocket message error:', err);
          }
        };
        
        websocket.onerror = (error) => {
          console.error('WebSocket error:', error);
          setConnectionStatus('error');
        };
        
        websocket.onclose = () => {
          console.log('WebSocket disconnected');
          setConnectionStatus('disconnected');
          // Attempt to reconnect after 3 seconds
          setTimeout(connectWebSocket, 3000);
        };
        
        setWs(websocket);
        
        return websocket;
      } catch (err) {
        console.error('WebSocket connection failed:', err);
        setConnectionStatus('error');
        return null;
      }
    };

    const websocket = connectWebSocket();
    
    return () => {
      if (websocket) {
        websocket.close();
      }
    };
  }, [userId]);

  // Initial load and when filters change
  useEffect(() => {
    fetchRecommendations();
  }, [fetchRecommendations]);

  const handleRateMovie = async (movieId, rating) => {
    try {
      await api.post('/rate', {
        user_id: userId,
        movie_id: movieId,
        rating: rating,
      });
      
      // Send to WebSocket for real-time update
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
          action: 'rate',
          movie_id: movieId,
          rating: rating,
        }));
      } else {
        // Fallback to HTTP refresh if WebSocket is not available
        fetchRecommendations();
      }
    } catch (err) {
      console.error('Failed to rate movie:', err);
      setError('Failed to submit rating. Please try again.');
    }
  };

  const handleRefresh = () => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        action: 'refresh',
        count: filters.count,
      }));
      setLoading(true);
    } else {
      fetchRecommendations();
    }
  };

  const handleViewDetails = (movie) => {
    setSelectedMovie(movie);
    // In a real app, this would open a detailed movie view
    alert(`Movie Details:\n\nTitle: ${movie.title}\nGenres: ${movie.genres?.join(', ') || 'N/A'}\nPredicted Rating: ${movie.predicted_rating?.toFixed(1) || 'N/A'}/5\n\nExplanation: ${movie.explanation || 'No explanation available'}`);
  };

  return (
    <div style={{ minHeight: '100vh', background: '#f9fafb', padding: '20px' }}>
      {/* Header */}
      <Header 
        userId={userId}
        onUserIdChange={setUserId}
        onRefresh={handleRefresh}
      />

      {/* Connection Status */}
      {connectionStatus !== 'connected' && (
        <div style={{
          background: connectionStatus === 'error' ? '#fee2e2' : '#fef3c7',
          color: connectionStatus === 'error' ? '#dc2626' : '#d97706',
          padding: '10px 20px',
          borderRadius: '8px',
          marginBottom: '20px',
          fontSize: '14px',
          textAlign: 'center',
        }}>
          {connectionStatus === 'error' 
            ? '⚠️ Real-time updates unavailable - using HTTP fallback'
            : '🔄 Connecting to real-time updates...'
          }
        </div>
      )}

      {/* Main Content */}
      <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
        <div 
          className="main-grid"
          style={{ 
            display: 'grid', 
            gridTemplateColumns: '300px 1fr', 
            gap: '20px' 
          }}
        >
          {/* Filters */}
          <div>
            <FilterPanel filters={filters} onFilterChange={setFilters} />
          </div>

          {/* Recommendations */}
          <div>
            {loading && <LoadingSpinner />}

            {error && (
              <ErrorMessage 
                error={error} 
                onRetry={fetchRecommendations}
              />
            )}

            {!loading && !error && (
              <>
                <div style={{ marginBottom: '20px', color: '#666' }}>
                  Found <strong>{recommendations.length}</strong> personalized recommendations
                  {connectionStatus === 'connected' && (
                    <span style={{ color: '#10b981', marginLeft: '10px' }}>
                      • Live updates enabled
                    </span>
                  )}
                </div>
                <div
                  className="movie-grid"
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                    gap: '20px',
                  }}
                >
                  {recommendations.map((movie) => (
                    <MovieCard
                      key={movie.movie_id}
                      movie={movie}
                      onRate={setRatingMovie}
                      onViewDetails={handleViewDetails}
                    />
                  ))}
                </div>
                
                {recommendations.length === 0 && (
                  <div style={{ textAlign: 'center', padding: '60px', color: '#666' }}>
                    <div style={{ fontSize: '48px', marginBottom: '20px' }}>🎭</div>
                    <div style={{ fontSize: '18px' }}>No recommendations found</div>
                    <div style={{ fontSize: '14px', marginTop: '10px' }}>
                      Try adjusting your filters or check if the model is trained
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      {/* Rating Modal */}
      {ratingMovie && (
        <RatingModal
          movie={ratingMovie}
          onClose={() => setRatingMovie(null)}
          onSubmit={handleRateMovie}
        />
      )}
    </div>
  );
}