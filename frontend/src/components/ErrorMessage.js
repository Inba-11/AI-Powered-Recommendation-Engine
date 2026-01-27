import React from 'react';

const ErrorMessage = ({ error, onRetry }) => {
  return (
    <div
      style={{
        background: '#fee2e2',
        border: '2px solid #ef4444',
        borderRadius: '12px',
        padding: '20px',
        color: '#dc2626',
        margin: '20px 0',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
        <span style={{ fontSize: '24px' }}>⚠️</span>
        <strong>Error</strong>
      </div>
      
      <p style={{ margin: '0 0 15px 0' }}>{error}</p>
      
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            background: '#dc2626',
            color: 'white',
            border: 'none',
            padding: '10px 20px',
            borderRadius: '8px',
            cursor: 'pointer',
            fontSize: '14px',
            fontWeight: '500',
            transition: 'background 0.2s',
          }}
          onMouseEnter={(e) => (e.target.style.background = '#b91c1c')}
          onMouseLeave={(e) => (e.target.style.background = '#dc2626')}
        >
          Try Again
        </button>
      )}
    </div>
  );
};

export default ErrorMessage;