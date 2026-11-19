/**
 * FiltersPanel Component
 * Phase 2B Week 4: Advanced Search & Filtering
 * 
 * Advanced filter UI with:
 * - Date range filters (presets + custom)
 * - Multi-select filters (authors, types, tags)
 * - Boolean filters (has_comments, has_insights)
 * - Range filters (word_count, quality_score)
 * - AI filters (sentiment, topics)
 */

import React, { useState } from 'react';
import type { SearchFilters } from '../../hooks/useSearch';
import './FiltersPanel.css';

interface FiltersPanelProps {
  filters: SearchFilters;
  onChange: (filters: SearchFilters) => void;
  onClear: () => void;
}

export const FiltersPanel: React.FC<FiltersPanelProps> = ({
  filters,
  onChange,
  onClear,
}) => {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(
    new Set(['date', 'content'])
  );
  
  // Toggle section expansion
  const toggleSection = (section: string) => {
    setExpandedSections(prev => {
      const next = new Set(prev);
      if (next.has(section)) {
        next.delete(section);
      } else {
        next.add(section);
      }
      return next;
    });
  };
  
  // Update filter
  const updateFilter = (key: keyof SearchFilters, value: any) => {
    onChange({
      ...filters,
      [key]: value,
    });
  };
  
  // Count active filters
  const activeFilterCount = Object.keys(filters).filter(key => {
    const value = filters[key as keyof SearchFilters];
    if (!value) return false;
    if (typeof value === 'object') {
      return Object.keys(value).length > 0;
    }
    return true;
  }).length;
  
  return (
    <div className="filters-panel">
      {/* Header */}
      <div className="filters-header">
        <h3 className="filters-title">
          Filters
          {activeFilterCount > 0 && (
            <span className="filters-count">{activeFilterCount}</span>
          )}
        </h3>
        {activeFilterCount > 0 && (
          <button
            type="button"
            className="filters-clear-btn"
            onClick={onClear}
          >
            Clear all
          </button>
        )}
      </div>
      
      {/* Date Range Filter */}
      <FilterSection
        title="Date Range"
        icon="📅"
        expanded={expandedSections.has('date')}
        onToggle={() => toggleSection('date')}
      >
        <div className="filter-presets">
          {['today', 'this_week', 'last_7_days', 'last_30_days', 'last_90_days', 'this_year'].map(preset => (
            <button
              key={preset}
              type="button"
              className={`preset-btn ${
                filters.date_range?.preset === preset ? 'active' : ''
              }`}
              onClick={() =>
                updateFilter('date_range', { preset })
              }
            >
              {preset.replace(/_/g, ' ')}
            </button>
          ))}
        </div>
        
        <div className="filter-custom-date">
          <div className="date-input-group">
            <label>From</label>
            <input
              type="date"
              value={filters.date_range?.start || ''}
              onChange={e =>
                updateFilter('date_range', {
                  ...filters.date_range,
                  start: e.target.value,
                  preset: undefined,
                })
              }
            />
          </div>
          <div className="date-input-group">
            <label>To</label>
            <input
              type="date"
              value={filters.date_range?.end || ''}
              onChange={e =>
                updateFilter('date_range', {
                  ...filters.date_range,
                  end: e.target.value,
                  preset: undefined,
                })
              }
            />
          </div>
        </div>
      </FilterSection>
      
      {/* Content Filters */}
      <FilterSection
        title="Content"
        icon="📄"
        expanded={expandedSections.has('content')}
        onToggle={() => toggleSection('content')}
      >
        <div className="filter-checkboxes">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={filters.has_comments || false}
              onChange={e => updateFilter('has_comments', e.target.checked || undefined)}
            />
            <span>Has comments</span>
          </label>
          
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={filters.has_insights || false}
              onChange={e => updateFilter('has_insights', e.target.checked || undefined)}
            />
            <span>Has AI insights</span>
          </label>
        </div>
        
        <div className="filter-range">
          <label>Word Count</label>
          <div className="range-inputs">
            <input
              type="number"
              placeholder="Min"
              value={filters.word_count?.min || ''}
              onChange={e =>
                updateFilter('word_count', {
                  ...filters.word_count,
                  min: e.target.value ? parseInt(e.target.value) : undefined,
                })
              }
            />
            <span>to</span>
            <input
              type="number"
              placeholder="Max"
              value={filters.word_count?.max || ''}
              onChange={e =>
                updateFilter('word_count', {
                  ...filters.word_count,
                  max: e.target.value ? parseInt(e.target.value) : undefined,
                })
              }
            />
          </div>
        </div>
      </FilterSection>
      
      {/* Status Filter */}
      <FilterSection
        title="Status"
        icon="🏷️"
        expanded={expandedSections.has('status')}
        onToggle={() => toggleSection('status')}
      >
        <div className="filter-radio-group">
          <label className="radio-label">
            <input
              type="radio"
              name="status"
              checked={!filters.status}
              onChange={() => updateFilter('status', undefined)}
            />
            <span>All</span>
          </label>
          
          {['draft', 'published', 'archived'].map(status => (
            <label key={status} className="radio-label">
              <input
                type="radio"
                name="status"
                checked={filters.status === status}
                onChange={() => updateFilter('status', status)}
              />
              <span>{status}</span>
            </label>
          ))}
        </div>
      </FilterSection>
      
      {/* AI Filters */}
      <FilterSection
        title="AI Insights"
        icon="🤖"
        expanded={expandedSections.has('ai')}
        onToggle={() => toggleSection('ai')}
      >
        <div className="filter-group">
          <label>Sentiment</label>
          <select
            value={filters.sentiment || ''}
            onChange={e => updateFilter('sentiment', e.target.value || undefined)}
            className="filter-select"
          >
            <option value="">Any</option>
            <option value="positive">Positive</option>
            <option value="negative">Negative</option>
            <option value="neutral">Neutral</option>
            <option value="mixed">Mixed</option>
          </select>
        </div>
        
        <div className="filter-range">
          <label>Quality Score</label>
          <div className="range-inputs">
            <input
              type="number"
              placeholder="Min"
              min="0"
              max="100"
              value={filters.quality_score?.min || ''}
              onChange={e =>
                updateFilter('quality_score', {
                  ...filters.quality_score,
                  min: e.target.value ? parseInt(e.target.value) : undefined,
                })
              }
            />
            <span>to</span>
            <input
              type="number"
              placeholder="Max"
              min="0"
              max="100"
              value={filters.quality_score?.max || ''}
              onChange={e =>
                updateFilter('quality_score', {
                  ...filters.quality_score,
                  max: e.target.value ? parseInt(e.target.value) : undefined,
                })
              }
            />
          </div>
        </div>
      </FilterSection>
      
      {/* Active Filters Display */}
      {activeFilterCount > 0 && (
        <div className="active-filters">
          <h4>Active Filters</h4>
          <div className="active-filters-list">
            {filters.date_range?.preset && (
              <FilterBadge
                label={`Date: ${filters.date_range.preset.replace(/_/g, ' ')}`}
                onRemove={() => updateFilter('date_range', undefined)}
              />
            )}
            {filters.date_range?.start && (
              <FilterBadge
                label={`From: ${filters.date_range.start}`}
                onRemove={() =>
                  updateFilter('date_range', {
                    ...filters.date_range,
                    start: undefined,
                  })
                }
              />
            )}
            {filters.has_comments && (
              <FilterBadge
                label="Has comments"
                onRemove={() => updateFilter('has_comments', undefined)}
              />
            )}
            {filters.has_insights && (
              <FilterBadge
                label="Has AI insights"
                onRemove={() => updateFilter('has_insights', undefined)}
              />
            )}
            {filters.status && (
              <FilterBadge
                label={`Status: ${filters.status}`}
                onRemove={() => updateFilter('status', undefined)}
              />
            )}
            {filters.sentiment && (
              <FilterBadge
                label={`Sentiment: ${filters.sentiment}`}
                onRemove={() => updateFilter('sentiment', undefined)}
              />
            )}
            {filters.quality_score && (
              <FilterBadge
                label={`Quality: ${filters.quality_score.min || 0}-${filters.quality_score.max || 100}`}
                onRemove={() => updateFilter('quality_score', undefined)}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// Filter Section Component
interface FilterSectionProps {
  title: string;
  icon: string;
  expanded: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}

const FilterSection: React.FC<FilterSectionProps> = ({
  title,
  icon,
  expanded,
  onToggle,
  children,
}) => {
  return (
    <div className="filter-section">
      <button
        type="button"
        className="filter-section-header"
        onClick={onToggle}
      >
        <span className="filter-section-icon">{icon}</span>
        <span className="filter-section-title">{title}</span>
        <span className={`filter-section-chevron ${expanded ? 'expanded' : ''}`}>
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M4 6l4 4 4-4"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>
      </button>
      
      {expanded && <div className="filter-section-content">{children}</div>}
    </div>
  );
};

// Filter Badge Component
interface FilterBadgeProps {
  label: string;
  onRemove: () => void;
}

const FilterBadge: React.FC<FilterBadgeProps> = ({ label, onRemove }) => {
  return (
    <div className="filter-badge">
      <span className="filter-badge-label">{label}</span>
      <button
        type="button"
        className="filter-badge-remove"
        onClick={onRemove}
        aria-label="Remove filter"
      >
        <svg
          width="12"
          height="12"
          viewBox="0 0 12 12"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path
            d="M9 3L3 9M3 3l6 6"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      </button>
    </div>
  );
};

export default FiltersPanel;
