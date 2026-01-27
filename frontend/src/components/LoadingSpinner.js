import React from 'react';

const LoadingSpinner = ({ message = "Loading recommendations..." }) => {
  return (
    <div style={{ textAlign: 'center', padding: '60px', color: '#666' }}>
      <div 
        style={{ 
          fontSize: '48px', 
          marginBottom: '20px',
          animation: 'spin 2s linear infinite',
        }}
      >
        🎬
      </div>
      <div style={{ fontSize: '18px' }}>{message}</div>
      
      <style jsx>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
};

export default LoadingSpinner;