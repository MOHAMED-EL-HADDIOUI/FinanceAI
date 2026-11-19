/**
 * Activity Filters Component
 * 
 * Filter panel for activity feed with multiple filter types.
 */

import React, { useState } from 'react';
import { FeedFilters } from '../../hooks/useActivityFeed';

interface ActivityFiltersProps {
  currentFilters: FeedFilters;
  onApplyFilters: (filters: FeedFilters) => void;
  onClose: () => void;
}

export const ActivityFilters: React.FC<ActivityFiltersProps> = ({
  currentFilters,
  onApplyFilters,
  onClose
}) => {
  const [filters, setFilters] = useState<FeedFilters>(currentFilters);

  const eventTypeOptions = [
    { value: 'document.created', label: 'Document Created' },
    { value: 'document.updated', label: 'Document Updated' },
    { value: 'document.deleted', label: 'Document Deleted' },
    { value: 'comment.added', label: 'Comment Added' },
    { value: 'comment.updated', label: 'Comment Updated' },
    { value: 'user.joined', label: 'User Joined' },
    { value: 'permission.granted', label: 'Permission Granted' }
  ];

  const resourceTypeOptions = [
    { value: 'document', label: 'Documents' },
    { value: 'comment', label: 'Comments' },
    { value: 'user', label: 'Users' },
    { value: 'permission', label: 'Permissions' }
  ];

  const toggleArrayFilter = (key: 'event_types' | 'resource_types', value: string) => {
    setFilters(prev => {
      const current = prev[key] || [];
      const newArray = current.includes(value)
        ? current.filter(v => v !== value)
        : [...current, value];
      
      return {
        ...prev,
        [key]: newArray.length > 0 ? newArray : undefined
      };
    });
  };

  const handleApply = () => {
    onApplyFilters(filters);
  };

  const handleReset = () => {
    setFilters({});
  };

  return (
    <div
      style={{
        padding: '16px',
        backgroundColor: '#f9fafb',
        borderBottom: '1px solid #e5e7eb'
      }}
    >
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
        {/* Event Types */}
        <div>
          <label
            style={{
              display: 'block',
              fontSize: '13px',
              fontWeight: 600,
              color: '#374151',
              marginBottom: '8px'
            }}
          >
            Event Types
          </label>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {eventTypeOptions.map(option => (
              <label
                key={option.value}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  fontSize: '13px',
                  color: '#4b5563',
                  cursor: 'pointer'
                }}
              >
                <input
                  type="checkbox"
                  checked={(filters.event_types || []).includes(option.value)}
                  onChange={() => toggleArrayFilter('event_types', option.value)}
                  style={{ marginRight: '8px' }}
                />
                {option.label}
              </label>
            ))}
          </div>
        </div>

        {/* Resource Types */}
        <div>
          <label
            style={{
              display: 'block',
              fontSize: '13px',
              fontWeight: 600,
              color: '#374151',
              marginBottom: '8px'
            }}
          >
            Resource Types
          </label>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {resourceTypeOptions.map(option => (
              <label
                key={option.value}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  fontSize: '13px',
                  color: '#4b5563',
                  cursor: 'pointer'
                }}
              >
                <input
                  type="checkbox"
                  checked={(filters.resource_types || []).includes(option.value)}
                  onChange={() => toggleArrayFilter('resource_types', option.value)}
                  style={{ marginRight: '8px' }}
                />
                {option.label}
              </label>
            ))}
          </div>
        </div>

        {/* Search Term */}
        <div>
          <label
            style={{
              display: 'block',
              fontSize: '13px',
              fontWeight: 600,
              color: '#374151',
              marginBottom: '8px'
            }}
          >
            Search Term
          </label>
          <input
            type="text"
            value={filters.search_term || ''}
            onChange={(e) => setFilters({ ...filters, search_term: e.target.value || undefined })}
            placeholder="Search in metadata..."
            style={{
              width: '100%',
              padding: '8px 12px',
              fontSize: '14px',
              border: '1px solid #d1d5db',
              borderRadius: '6px',
              outline: 'none'
            }}
          />
        </div>

        {/* Date Range */}
        <div>
          <label
            style={{
              display: 'block',
              fontSize: '13px',
              fontWeight: 600,
              color: '#374151',
              marginBottom: '8px'
            }}
          >
            Date Range
          </label>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <input
              type="date"
              value={
                filters.start_date
                  ? new Date(filters.start_date).toISOString().split('T')[0]
                  : ''
              }
              onChange={(e) =>
                setFilters({
                  ...filters,
                  start_date: e.target.value ? new Date(e.target.value).toISOString() : undefined
                })
              }
              style={{
                flex: 1,
                padding: '8px 12px',
                fontSize: '14px',
                border: '1px solid #d1d5db',
                borderRadius: '6px'
              }}
            />
            <span style={{ color: '#6b7280' }}>to</span>
            <input
              type="date"
              value={
                filters.end_date
                  ? new Date(filters.end_date).toISOString().split('T')[0]
                  : ''
              }
              onChange={(e) =>
                setFilters({
                  ...filters,
                  end_date: e.target.value ? new Date(e.target.value).toISOString() : undefined
                })
              }
              style={{
                flex: 1,
                padding: '8px 12px',
                fontSize: '14px',
                border: '1px solid #d1d5db',
                borderRadius: '6px'
              }}
            />
          </div>
        </div>
      </div>

      {/* Actions */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'flex-end',
          gap: '12px',
          marginTop: '16px',
          paddingTop: '16px',
          borderTop: '1px solid #e5e7eb'
        }}
      >
        <button
          onClick={handleReset}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            borderRadius: '6px',
            border: '1px solid #d1d5db',
            backgroundColor: '#ffffff',
            color: '#6b7280',
            cursor: 'pointer'
          }}
        >
          Reset
        </button>

        <button
          onClick={onClose}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            borderRadius: '6px',
            border: '1px solid #d1d5db',
            backgroundColor: '#ffffff',
            color: '#374151',
            cursor: 'pointer'
          }}
        >
          Cancel
        </button>

        <button
          onClick={handleApply}
          style={{
            padding: '8px 24px',
            fontSize: '14px',
            fontWeight: 500,
            borderRadius: '6px',
            border: 'none',
            backgroundColor: '#3b82f6',
            color: '#ffffff',
            cursor: 'pointer'
          }}
        >
          Apply Filters
        </button>
      </div>
    </div>
  );
};
