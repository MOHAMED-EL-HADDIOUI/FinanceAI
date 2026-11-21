/**
 * SearchResults Component
 * Phase 2B Week 4: Advanced Search & Filtering
 * 
 * Display search results with:
 * - Result cards with highlighting
 * - Snippet preview
 * - Metadata badges
 * - Relevance score
 * - Pagination
 * - Sort options
 * - Click tracking
 */

import React from 'react';
import type { SearchResult } from '../../hooks/useSearch';
import { SafeHighlight } from './SafeHighlight';
import './SearchResults.css';

interface SearchResultsProps {
  results: SearchResult[];
  total: number;
  loading: boolean;
  error: string | null;
  query: string;
  sortBy: string;
  onSortChange: (sortBy: string) => void;
  currentPage: number;
  pageSize: number;
  hasMore: boolean;
  onPageChange: (page: number) => void;
  onResultClick: (result: SearchResult, position: number) => void;
  executionTimeMs: number;
}

export const SearchResults: React.FC<SearchResultsProps> = ({
  results,
  total,
  loading,
  error,
  query,
  sortBy,
  onSortChange,
  currentPage,
  pageSize,
  hasMore,
  onPageChange,
  onResultClick,
  executionTimeMs,
}) => {
  // Calculate pagination
  const totalPages = Math.ceil(total / pageSize);
  const startResult = (currentPage - 1) * pageSize + 1;
  const endResult = Math.min(currentPage * pageSize, total);
  
  // Loading state
  if (loading && results.length === 0) {
    return (
      <div className="search-results">
        <div className="results-loading">
          <div className="loading-spinner" />
          <p>Searching...</p>
        </div>
      </div>
    );
  }
  
  // Error state
  if (error) {
    return (
      <div className="search-results">
        <div className="results-error">
          <div className="error-icon">⚠️</div>
          <h3>Search Error</h3>
          <p>{error}</p>
        </div>
      </div>
    );
  }
  
  // Empty state
  if (results.length === 0 && query) {
    return (
      <div className="search-results">
        <div className="results-empty">
          <div className="empty-icon">🔍</div>
          <h3>No results found</h3>
          <p>Try adjusting your search query or filters</p>
        </div>
      </div>
    );
  }
  
  // Results
  return (
    <div className="search-results">
      {/* Results Header */}
      <div className="results-header">
        <div className="results-info">
          {total > 0 ? (
            <>
              Showing <strong>{startResult}-{endResult}</strong> of{' '}
              <strong>{total}</strong> results
              <span className="results-time">
                ({executionTimeMs}ms)
              </span>
            </>
          ) : (
            'No results'
          )}
        </div>
        
        {total > 0 && (
          <div className="results-sort">
            <label>Sort by:</label>
            <select
              value={sortBy}
              onChange={e => onSortChange(e.target.value)}
              className="sort-select"
            >
              <option value="relevance">Relevance</option>
              <option value="date">Date</option>
              <option value="title">Title</option>
              <option value="quality">Quality</option>
            </select>
          </div>
        )}
      </div>
      
      {/* Results List */}
      <div className="results-list">
        {results.map((result, index) => (
          <ResultCard
            key={result.id}
            result={result}
            position={startResult + index}
            onClick={() => onResultClick(result, startResult + index)}
          />
        ))}
      </div>
      
      {/* Pagination */}
      {totalPages > 1 && (
        <div className="results-pagination">
          <button
            type="button"
            className="pagination-btn"
            onClick={() => onPageChange(currentPage - 1)}
            disabled={currentPage === 1 || loading}
          >
            ← Previous
          </button>
          
          <div className="pagination-pages">
            {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
              let pageNum;
              if (totalPages <= 7) {
                pageNum = i + 1;
              } else if (currentPage <= 4) {
                pageNum = i + 1;
              } else if (currentPage >= totalPages - 3) {
                pageNum = totalPages - 6 + i;
              } else {
                pageNum = currentPage - 3 + i;
              }
              
              return (
                <button
                  key={pageNum}
                  type="button"
                  className={`pagination-page ${
                    currentPage === pageNum ? 'active' : ''
                  }`}
                  onClick={() => onPageChange(pageNum)}
                  disabled={loading}
                >
                  {pageNum}
                </button>
              );
            })}
          </div>
          
          <button
            type="button"
            className="pagination-btn"
            onClick={() => onPageChange(currentPage + 1)}
            disabled={!hasMore || loading}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
};

// Result Card Component
interface ResultCardProps {
  result: SearchResult;
  position: number;
  onClick: () => void;
}

const ResultCard: React.FC<ResultCardProps> = ({ result, position, onClick }) => {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays} days ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)} months ago`;
    return date.toLocaleDateString();
  };
  
  return (
    <div className="result-card" onClick={onClick}>
      {/* Position Badge */}
      <div className="result-position">{position}</div>
      
      {/* Main Content */}
      <div className="result-content">
        {/* Title */}
        <h3 className="result-title">{result.title}</h3>
        
        {/* Snippet with highlighting */}
        <div className="result-snippet">
          <SafeHighlight text={result.snippet} />
        </div>
        
        {/* Metadata */}
        <div className="result-metadata">
          {result.document_type && (
            <span className="metadata-badge badge-type">
              {result.document_type}
            </span>
          )}
          
          <span className="metadata-badge badge-status">
            {result.status}
          </span>
          
          <span className="metadata-item">
            📅 {formatDate(result.created_at)}
          </span>
          
          {result.word_count && (
            <span className="metadata-item">
              📄 {result.word_count.toLocaleString()} words
            </span>
          )}
          
          {result.comment_count > 0 && (
            <span className="metadata-item">
              💬 {result.comment_count} {result.comment_count === 1 ? 'comment' : 'comments'}
            </span>
          )}
        </div>
        
        {/* Tags */}
        {result.tags.length > 0 && (
          <div className="result-tags">
            {result.tags.slice(0, 5).map((tag, index) => (
              <span key={index} className="result-tag">
                {tag}
              </span>
            ))}
            {result.tags.length > 5 && (
              <span className="result-tag-more">
                +{result.tags.length - 5} more
              </span>
            )}
          </div>
        )}
      </div>
      
      {/* Relevance Score */}
      <div className="result-score">
        <div className="score-bar">
          <div
            className="score-fill"
            style={{ width: `${result.relevance_score * 100}%` }}
          />
        </div>
        <span className="score-label">
          {Math.round(result.relevance_score * 100)}% match
        </span>
      </div>
    </div>
  );
};

export default SearchResults;
