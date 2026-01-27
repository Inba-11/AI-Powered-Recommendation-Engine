import React, { useState } from 'react';

const RatingModal = ({ movie, onClose, onSubmit }) => {
  const [rating, setRating] = useState(0);
  const [hoveredRating, setHoveredRating] = useState(0);

  const handleSubmit = () => {
    if (rating > 0) {
      onSubmit(movie.movie_id, rating);
      onClose();
    }
  };

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'rgba(0,0,0,0.7)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 1000,
      }}
      onClick={handleBackdropClick}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          background: 'white',
          borderRadius: '16px',
          padding: '40px',
          maxWidth: '500px',
          width: '90%',
          maxHeight: '90vh',
          overflow: 'auto',
        }}
      >
        <h2 style={{ margin: '0 0 20px 0', color: '#333' }}>
          Rate: {movie.title}
        </h2>
        
        <div style={{ textAlign: 'center', margin: '30px 0' }}>
          <div style={{ fontSize: '48px', marginBottom: '10px' }}>
            {[1, 2, 3, 4, 5].map((star) => (
              <span
                key={star}
                onClick={() => setRating(star)}
                onMouseEnter={() => setHoveredRating(star)}
                onMouseLeave={() => setHoveredRating(0)}
                style={{
                  cursor: 'pointer',
                  color: star <= (hoveredRating || rating) ? '#fbbf24' : '#d1d5db',
                  transition: 'color 0.2s',
                  userSelect: 'none',
                }}
              >
                ★
              </span>
            ))}
          </div>
          <div style={{ color: '#666', fontSize: '14px' }}>
            {rating > 0 ? `You rated: ${rating}/5` : 'Click to rate'}
          </div>
        </div>
        
        <div style={{ display: 'flex', gap: '10px' }}>
          <button
            onClick={onClose}
            style={{
              flex: 1,
              padding: '12px',
              background: '#e5e7eb',
              border: 'none',
              borderRadius: '8px',
              cursor: 'pointer',
              fontSize: '16px',
              fontWeight: '500',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => (e.target.style.background = '#d1d5db')}
            onMouseLeave={(e) => (e.target.style.background = '#e5e7eb')}
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={rating === 0}
            style={{
              flex: 1,
              padding: '12px',
              background: rating > 0 ? '#667eea' : '#d1d5db',
              border: 'none',
              borderRadius: '8px',
              color: 'white',
              cursor: rating > 0 ? 'pointer' : 'not-allowed',
              fontSize: '16px',
              fontWeight: '600',
              transition: 'background 0.2s',
            }}
            onMouseEnter={(e) => {
              if (rating > 0) e.target.style.background = '#5a67d8';
            }}
            onMouseLeave={(e) => {
              if (rating > 0) e.target.style.background = '#667eea';
            }}
          >
            Submit Rating
          </button>
        </div>
      </div>
    </div>
  );
};

export default RatingModal;