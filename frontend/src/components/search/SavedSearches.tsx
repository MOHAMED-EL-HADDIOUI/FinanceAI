/**
 * SavedSearches Component
 * Phase 2B Week 4: Advanced Search & Filtering
 * 
 * Manage saved searches with:
 * - List of user's saved searches
 * - Execute button
 * - Edit/delete actions
 * - Share toggle
 * - Usage statistics
 */

import React, { useState } from 'react';
import type { SavedSearch } from '../../hooks/useSearch';
import './SavedSearches.css';

interface SavedSearchesProps {
  savedSearches: SavedSearch[];
  loading: boolean;
  onExecute: (savedSearchId: string) => void;
  onDelete: (savedSearchId: string) => void;
  onUpdate: (savedSearchId: string, updates: Partial<SavedSearch>) => void;
}

export const SavedSearches: React.FC<SavedSearchesProps> = ({
  savedSearches,
  loading,
  onExecute,
  onDelete,
  onUpdate,
}) => {
  const [deletingId, setDeletingId] = useState<string | null>(null);
  
  const handleDelete = async (id: string) => {
    if (!window.confirm('Delete this saved search?')) return;
    
    setDeletingId(id);
    try {
      await onDelete(id);
    } finally {
      setDeletingId(null);
    }
  };
  
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };
  
  if (loading) {
    return (
      <div className="saved-searches">
        <div className="saved-searches-loading">
          <div className="loading-spinner-small" />
          <span>Loading saved searches...</span>
        </div>
      </div>
    );
  }
  
  if (savedSearches.length === 0) {
    return (
      <div className="saved-searches">
        <div className="saved-searches-empty">
          <div className="empty-icon">🔖</div>
          <p>No saved searches yet</p>
          <span className="empty-hint">
            Save your frequent searches for quick access
          </span>
        </div>
      </div>
    );
  }
  
  return (
    <div className="saved-searches">
      <div className="saved-searches-header">
        <h3>Saved Searches</h3>
        <span className="saved-searches-count">{savedSearches.length}</span>
      </div>
      
      <div className="saved-searches-list">
        {savedSearches.map(search => (
          <div key={search.id} className="saved-search-card">
            <div className="saved-search-header">
              <div className="saved-search-title-row">
                <h4 className="saved-search-name">{search.name}</h4>
                {search.is_public && (
                  <span className="saved-search-badge public">Public</span>
                )}
              </div>
              
              {search.description && (
                <p className="saved-search-description">{search.description}</p>
              )}
            </div>
            
            <div className="saved-search-query">
              <span className="query-label">Query:</span>
              <code className="query-text">{search.query_text}</code>
            </div>
            
            <div className="saved-search-stats">
              <span className="stat-item">
                📊 {search.execution_count} {search.execution_count === 1 ? 'use' : 'uses'}
              </span>
              <span className="stat-item">
                📅 Saved {formatDate(search.created_at)}
              </span>
              {search.last_executed_at && (
                <span className="stat-item">
                  🕒 Last used {formatDate(search.last_executed_at)}
                </span>
              )}
            </div>
            
            <div className="saved-search-actions">
              <button
                type="button"
                className="saved-search-btn execute"
                onClick={() => onExecute(search.id)}
              >
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                  <path
                    d="M7 13A6 6 0 1 0 7 1a6 6 0 0 0 0 12zM15 15l-3.35-3.35"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                Execute
              </button>
              
              <button
                type="button"
                className="saved-search-btn delete"
                onClick={() => handleDelete(search.id)}
                disabled={deletingId === search.id}
              >
                {deletingId === search.id ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SavedSearches;
