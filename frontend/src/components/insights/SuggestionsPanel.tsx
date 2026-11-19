/**
 * SuggestionsPanel Component
 * 
 * Display and manage writing suggestions:
 * - List suggestions by type
 * - Apply/Dismiss actions
 * - Filter by category
 * - Bulk operations
 */

import React, { useState } from 'react';
import useInsights, { Suggestion } from '../../hooks/useInsights';
import './SuggestionsPanel.css';

interface SuggestionsPanelProps {
  documentId: string;
  onApply?: (suggestion: Suggestion) => void;
}

const SuggestionsPanel: React.FC<SuggestionsPanelProps> = ({
  documentId,
  onApply
}) => {
  const { suggestions, applySuggestion, dismissSuggestion } = useInsights({ documentId });
  
  const [filter, setFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'severity' | 'type'>('severity');

  // Filter suggestions
  const filteredSuggestions = suggestions.filter(s => {
    if (filter === 'all') return !s.status.applied && !s.status.dismissed;
    return s.type === filter && !s.status.applied && !s.status.dismissed;
  });

  // Sort suggestions
  const sortedSuggestions = [...filteredSuggestions].sort((a, b) => {
    if (sortBy === 'severity') {
      const severityOrder = { error: 0, warning: 1, info: 2 };
      return severityOrder[a.severity] - severityOrder[b.severity];
    }
    return a.type.localeCompare(b.type);
  });

  // Get counts by type
  const counts = {
    grammar: suggestions.filter(s => s.type === 'grammar' && !s.status.applied && !s.status.dismissed).length,
    style: suggestions.filter(s => s.type === 'style' && !s.status.applied && !s.status.dismissed).length,
    readability: suggestions.filter(s => s.type === 'readability' && !s.status.applied && !s.status.dismissed).length,
    vocabulary: suggestions.filter(s => s.type === 'vocabulary' && !s.status.applied && !s.status.dismissed).length
  };

  const handleApply = async (suggestion: Suggestion) => {
    await applySuggestion(suggestion.id);
    onApply?.(suggestion);
  };

  if (suggestions.length === 0) {
    return (
      <div className="suggestions-panel">
        <div className="suggestions-panel__empty">
          <span className="suggestions-panel__empty-icon">✨</span>
          <h3>No Suggestions</h3>
          <p>Your document looks great!</p>
        </div>
      </div>
    );
  }

  return (
    <div className="suggestions-panel">
      <div className="suggestions-panel__header">
        <h3>Writing Suggestions</h3>
        <span className="suggestions-panel__count">
          {filteredSuggestions.length} pending
        </span>
      </div>

      <div className="suggestions-panel__filters">
        <button
          className={`suggestions-panel__filter ${filter === 'all' ? 'active' : ''}`}
          onClick={() => setFilter('all')}
        >
          All ({counts.grammar + counts.style + counts.readability + counts.vocabulary})
        </button>
        <button
          className={`suggestions-panel__filter ${filter === 'grammar' ? 'active' : ''}`}
          onClick={() => setFilter('grammar')}
        >
          Grammar ({counts.grammar})
        </button>
        <button
          className={`suggestions-panel__filter ${filter === 'style' ? 'active' : ''}`}
          onClick={() => setFilter('style')}
        >
          Style ({counts.style})
        </button>
        <button
          className={`suggestions-panel__filter ${filter === 'readability' ? 'active' : ''}`}
          onClick={() => setFilter('readability')}
        >
          Readability ({counts.readability})
        </button>
        <button
          className={`suggestions-panel__filter ${filter === 'vocabulary' ? 'active' : ''}`}
          onClick={() => setFilter('vocabulary')}
        >
          Vocabulary ({counts.vocabulary})
        </button>
      </div>

      <div className="suggestions-panel__list">
        {sortedSuggestions.map(suggestion => (
          <div
            key={suggestion.id}
            className={`suggestions-panel__item ${suggestion.severity}`}
          >
            <div className="suggestions-panel__item-header">
              <span className={`suggestions-panel__severity ${suggestion.severity}`}>
                {suggestion.severity === 'error' && '❌'}
                {suggestion.severity === 'warning' && '⚠️'}
                {suggestion.severity === 'info' && '💡'}
                {suggestion.severity}
              </span>
              <span className="suggestions-panel__type">{suggestion.type}</span>
            </div>

            <div className="suggestions-panel__item-content">
              <div className="suggestions-panel__original">
                <strong>Original:</strong>
                <code>{suggestion.original_text}</code>
              </div>
              {suggestion.suggested_text && (
                <div className="suggestions-panel__suggested">
                  <strong>Suggested:</strong>
                  <code>{suggestion.suggested_text}</code>
                </div>
              )}
              {suggestion.explanation && (
                <p className="suggestions-panel__explanation">
                  {suggestion.explanation}
                </p>
              )}
            </div>

            <div className="suggestions-panel__item-actions">
              <button
                onClick={() => handleApply(suggestion)}
                className="suggestions-panel__apply-btn"
              >
                Apply
              </button>
              <button
                onClick={() => dismissSuggestion(suggestion.id)}
                className="suggestions-panel__dismiss-btn"
              >
                Dismiss
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SuggestionsPanel;
