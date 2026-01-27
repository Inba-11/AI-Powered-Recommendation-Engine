import React from 'react';

const Header = ({ userId, onUserIdChange, onRefresh }) => {
  return (
    <header
      style={{
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        borderRadius: '16px',
        padding: '40px',
        marginBottom: '30px',
        color: 'white',
        boxShadow: '0 10px 30px rgba(0,0,0,0.2)',
      }}
    >
      <h1 style={{ margin: '0 0 10px 0', fontSize: '36px', fontWeight: '700' }}>
        🎬 AI Movie Recommender
      </h1>
      <p style={{ margin: 0, fontSize: '18px', opacity: 0.9 }}>
        Powered by Hybrid Neural Collaborative Filtering
      </p>
      
      <div style={{ marginTop: '20px', display: 'flex', gap: '15px', alignItems: 'center', flexWrap: 'wrap' }}>
        <label style={{ fontSize: '16px' }}>User ID:</label>
        <input
          type="number"
          min="1"
          value={userId}
          onChange={(e) => onUserIdChange(parseInt(e.target.value) || 1)}
          style={{
            padding: '10px 15px',
            borderRadius: '8px',
            border: 'none',
            fontSize: '16px',
            width: '100px',
            outline: 'none',
          }}
        />
        <button
          onClick={onRefresh}
          style={{
            padding: '10px 20px',
            background: 'rgba(255,255,255,0.2)',
            border: '2px solid white',
            borderRadius: '8px',
            color: 'white',
            cursor: 'pointer',
            fontSize: '16px',
            fontWeight: '600',
            transition: 'background 0.2s',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
          onMouseEnter={(e) => (e.target.style.background = 'rgba(255,255,255,0.3)')}
          onMouseLeave={(e) => (e.target.style.background = 'rgba(255,255,255,0.2)')}
        >
          🔄 Refresh
        </button>
      </div>
    </header>
  );
};

export default Header;