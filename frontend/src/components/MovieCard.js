import React, { useState } from 'react';

const MovieCard = ({ movie, onRate, onViewDetails }) => {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div
      className="movie-card"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      style={{
        position: 'relative',
        borderRadius: '12px',
        overflow: 'hidden',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        boxShadow: isHovered
          ? '0 20px 40px rgba(0,0,0,0.3)'
          : '0 10px 20px rgba(0,0,0,0.2)',
        transform: isHovered ? 'translateY(-8px)' : 'translateY(0)',
        transition: 'all 0.3s ease',
        cursor: 'pointer',
      }}
    >
      {movie.poster_url && (
        <img
          src={movie.poster_url}
          alt={movie.title}
          style={{
            width: '100%',
            height: '300px',
            objectFit: 'cover',
          }}
          onError={(e) => {
            e.target.style.display = 'none';
          }}
        />
      )}
      
      <div style={{ padding: '20px', color: 'white' }}>
        <h3 style={{ margin: '0 0 10px 0', fontSize: '18px', fontWeight: '600' }}>
          {movie.title}
        </h3>
        
        {movie.genres && (
          <div style={{ marginBottom: '10px' }}>
            {movie.genres.slice(0, 3).map((genre, idx) => (
              <span
                key={idx}
                style={{
                  display: 'inline-block',
                  padding: '4px 12px',
                  marginRight: '6px',
                  marginBottom: '6px',
                  background: 'rgba(255,255,255,0.2)',
                  borderRadius: '20px',
                  fontSize: '12px',
                }}
              >
                {genre}
              </span>
            ))}
          </div>
        )}
        
        {movie.predicted_rating && (
          <div style={{ marginBottom: '10px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{ fontSize: '14px', opacity: 0.9 }}>Predicted Rating:</div>
              <div style={{ fontSize: '20px', fontWeight: 'bold' }}>
                ⭐ {movie.predicted_rating.toFixed(1)}/5
              </div>
            </div>
            {movie.confidence && (
              <div
                style={{
                  marginTop: '6px',
                  height: '4px',
                  background: 'rgba(255,255,255,0.3)',
                  borderRadius: '2px',
                  overflow: 'hidden',
                }}
              >
                <div
                  style={{
                    height: '100%',
                    width: `${movie.confidence * 100}%`,
                    background: '#4ade80',
                    transition: 'width 0.3s ease',
                  }}
                />
              </div>
            )}
          </div>
        )}
        
        {movie.explanation && (
          <p style={{ fontSize: '13px', opacity: 0.85, margin: '10px 0' }}>
            {movie.explanation}
          </p>
        )}
        
        <div style={{ display: 'flex', gap: '10px', marginTop: '15px' }}>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onViewDetails(movie);
            }}
            style={{
              flex: 1,
              padding: '10px',
              background: 'rgba(255,255,255,0.2)',
              border: 'none',
              borderRadius: '8px',
              color: 'white',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: '500',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => (e.target.style.background = 'rgba(255,255,255,0.3)')}
            onMouseLeave={(e) => (e.target.style.background = 'rgba(255,255,255,0.2)')}
          >
            Details
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onRate(movie);
            }}
            style={{
              flex: 1,
              padding: '10px',
              background: 'rgba(255,255,255,0.9)',
              border: 'none',
              borderRadius: '8px',
              color: '#667eea',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: '600',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => (e.target.style.background = 'white')}
            onMouseLeave={(e) => (e.target.style.background = 'rgba(255,255,255,0.9)')}
          >
            Rate It
          </button>
        </div>
      </div>
      
      {isHovered && (
        <div
          style={{
            position: 'absolute',
            top: '10px',
            right: '10px',
            background: 'rgba(0,0,0,0.7)',
            padding: '8px 12px',
            borderRadius: '8px',
            fontSize: '12px',
            color: 'white',
          }}
        >
          Click for more
        </div>
      )}
    </div>
  );
};

export default MovieCard;