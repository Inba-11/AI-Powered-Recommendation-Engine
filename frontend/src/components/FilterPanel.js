import React from 'react';

const FilterPanel = ({ filters, onFilterChange }) => {
  return (
    <div
      style={{
        background: 'white',
        borderRadius: '12px',
        padding: '20px',
        marginBottom: '20px',
        boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
      }}
    >
      <h3 style={{ margin: '0 0 15px 0', color: '#333' }}>Filters</h3>
      
      <div style={{ display: 'grid', gap: '15px' }}>
        <div>
          <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px', color: '#666' }}>
            Number of recommendations
          </label>
          <input
            type="number"
            min="1"
            max="50"
            value={filters.count}
            onChange={(e) => onFilterChange({ ...filters, count: parseInt(e.target.value) || 1 })}
            style={{
              width: '100%',
              padding: '10px',
              border: '2px solid #e5e7eb',
              borderRadius: '8px',
              fontSize: '14px',
              outline: 'none',
              transition: 'border-color 0.2s',
            }}
            onFocus={(e) => (e.target.style.borderColor = '#667eea')}
            onBlur={(e) => (e.target.style.borderColor = '#e5e7eb')}
          />
        </div>
        
        <div>
          <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px', color: '#666' }}>
            Diversity ({filters.diversity.toFixed(1)})
          </label>
          <input
            type="range"
            min="0"
            max="1"
            step="0.1"
            value={filters.diversity}
            onChange={(e) => onFilterChange({ ...filters, diversity: parseFloat(e.target.value) })}
            style={{ 
              width: '100%',
              height: '6px',
              borderRadius: '3px',
              background: '#e5e7eb',
              outline: 'none',
              cursor: 'pointer',
            }}
          />
          <div style={{ fontSize: '12px', color: '#999', marginTop: '4px' }}>
            Higher = more variety in recommendations
          </div>
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <input
            type="checkbox"
            id="excludeRated"
            checked={filters.excludeRated}
            onChange={(e) => onFilterChange({ ...filters, excludeRated: e.target.checked })}
            style={{ 
              width: '18px', 
              height: '18px',
              cursor: 'pointer',
            }}
          />
          <label 
            htmlFor="excludeRated"
            style={{ 
              fontSize: '14px', 
              color: '#666',
              cursor: 'pointer',
              userSelect: 'none',
            }}
          >
            Exclude already rated movies
          </label>
        </div>
      </div>
    </div>
  );
};

export default FilterPanel;