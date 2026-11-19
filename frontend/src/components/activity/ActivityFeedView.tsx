/**
 * Activity Feed View Component
 * 
 * Main unified activity feed with filtering and infinite scroll.
 */

import React, { useState } from 'react';
import {
  useActivityFeed,
  FeedFilters,
  ActivityEvent
} from '../../hooks/useActivityFeed';
import { ActivityFilters } from './ActivityFilters';

interface ActivityFeedViewProps {
  organizationId: string;
  userId?: string;
  showFilters?: boolean;
  compact?: boolean;
  height?: string;
}

export const ActivityFeedView: React.FC<ActivityFeedViewProps> = ({
  organizationId,
  userId,
  showFilters = true,
  compact = false,
  height = '600px'
}) => {
  const [showFilterPanel, setShowFilterPanel] = useState(false);

  const {
    feed,
    total,
    hasMore,
    appliedFilters,
    loading,
    error,
    loadMore,
    applyFilters,
    clearFilters,
    refresh
  } = useActivityFeed({
    organizationId,
    userId,
    limit: 50,
    autoLoad: true
  });

  const handleApplyFilters = (filters: FeedFilters) => {
    applyFilters(filters);
    setShowFilterPanel(false);
  };

  const getEventIcon = (eventType: string): string => {
    if (eventType.startsWith('document.')) {
      if (eventType.includes('created')) return '📄';
      if (eventType.includes('updated')) return '✏️';
      if (eventType.includes('deleted')) return '🗑️';
      return '📄';
    }
    if (eventType.startsWith('comment.')) return '💬';
    if (eventType.startsWith('user.')) return '👤';
    if (eventType.startsWith('permission.')) return '🔐';
    return '📌';
  };

  const formatTimestamp = (timestamp: string): string => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    
    return date.toLocaleDateString();
  };

  const renderEvent = (event: ActivityEvent) => {
    const icon = getEventIcon(event.event_type);
    const displayText = event.display_text || event.event_type;

    return (
      <div
        key={event.id}
        className={`activity-event ${compact ? 'compact' : ''}`}
        style={{
          display: 'flex',
          alignItems: 'flex-start',
          padding: compact ? '8px 12px' : '12px 16px',
          borderBottom: '1px solid #e5e7eb',
          transition: 'background-color 0.2s',
          cursor: 'pointer'
        }}
        onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f9fafb'}
        onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
      >
        {/* Icon */}
        <div
          style={{
            fontSize: compact ? '20px' : '24px',
            marginRight: compact ? '8px' : '12px',
            flexShrink: 0
          }}
        >
          {icon}
        </div>

        {/* Content */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              fontSize: compact ? '13px' : '14px',
              color: '#111827',
              marginBottom: '4px',
              lineHeight: '1.4'
            }}
          >
            {displayText}
          </div>

          {/* Metadata */}
          {!compact && event.metadata && Object.keys(event.metadata).length > 0 && (
            <div
              style={{
                fontSize: '12px',
                color: '#6b7280',
                marginTop: '4px'
              }}
            >
              {event.metadata.title && (
                <span style={{ fontWeight: 500 }}>
                  {event.metadata.title}
                </span>
              )}
            </div>
          )}

          {/* Actor */}
          {event.actor_id && (
            <div
              style={{
                fontSize: '12px',
                color: '#9ca3af',
                marginTop: '4px'
              }}
            >
              by {event.actor_id.split('@')[0]}
            </div>
          )}
        </div>

        {/* Timestamp */}
        <div
          style={{
            fontSize: '12px',
            color: '#9ca3af',
            whiteSpace: 'nowrap',
            marginLeft: '12px',
            flexShrink: 0
          }}
        >
          {formatTimestamp(event.created_at)}
        </div>
      </div>
    );
  };

  return (
    <div
      className="activity-feed-view"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height,
        backgroundColor: '#ffffff',
        border: '1px solid #e5e7eb',
        borderRadius: '8px',
        overflow: 'hidden'
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: '16px',
          borderBottom: '1px solid #e5e7eb',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          backgroundColor: '#f9fafb'
        }}
      >
        <div>
          <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>
            Activity Feed
          </h3>
          <div style={{ fontSize: '13px', color: '#6b7280', marginTop: '4px' }}>
            {total.toLocaleString()} total events
            {Object.keys(appliedFilters).length > 0 && (
              <span> · {Object.keys(appliedFilters).length} filters active</span>
            )}
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          {showFilters && (
            <button
              onClick={() => setShowFilterPanel(!showFilterPanel)}
              style={{
                padding: '8px 16px',
                fontSize: '14px',
                borderRadius: '6px',
                border: '1px solid #d1d5db',
                backgroundColor: showFilterPanel ? '#3b82f6' : '#ffffff',
                color: showFilterPanel ? '#ffffff' : '#374151',
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              🔍 Filters
            </button>
          )}

          <button
            onClick={refresh}
            disabled={loading}
            style={{
              padding: '8px 16px',
              fontSize: '14px',
              borderRadius: '6px',
              border: '1px solid #d1d5db',
              backgroundColor: '#ffffff',
              color: '#374151',
              cursor: loading ? 'not-allowed' : 'pointer',
              opacity: loading ? 0.6 : 1
            }}
          >
            🔄 Refresh
          </button>

          {Object.keys(appliedFilters).length > 0 && (
            <button
              onClick={clearFilters}
              style={{
                padding: '8px 16px',
                fontSize: '14px',
                borderRadius: '6px',
                border: '1px solid #ef4444',
                backgroundColor: '#ffffff',
                color: '#ef4444',
                cursor: 'pointer'
              }}
            >
              Clear Filters
            </button>
          )}
        </div>
      </div>

      {/* Filter Panel */}
      {showFilterPanel && (
        <ActivityFilters
          currentFilters={appliedFilters}
          onApplyFilters={handleApplyFilters}
          onClose={() => setShowFilterPanel(false)}
        />
      )}

      {/* Feed Content */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          position: 'relative'
        }}
      >
        {error && (
          <div
            style={{
              padding: '16px',
              backgroundColor: '#fee2e2',
              color: '#991b1b',
              textAlign: 'center'
            }}
          >
            Error: {error.message}
          </div>
        )}

        {loading && feed.length === 0 ? (
          <div
            style={{
              padding: '32px',
              textAlign: 'center',
              color: '#6b7280'
            }}
          >
            Loading activity feed...
          </div>
        ) : feed.length === 0 ? (
          <div
            style={{
              padding: '32px',
              textAlign: 'center',
              color: '#6b7280'
            }}
          >
            No activity events found
          </div>
        ) : (
          <>
            {feed.map(renderEvent)}

            {/* Load More */}
            {hasMore && (
              <div style={{ padding: '16px', textAlign: 'center' }}>
                <button
                  onClick={loadMore}
                  disabled={loading}
                  style={{
                    padding: '10px 24px',
                    fontSize: '14px',
                    borderRadius: '6px',
                    border: '1px solid #d1d5db',
                    backgroundColor: '#ffffff',
                    color: '#374151',
                    cursor: loading ? 'not-allowed' : 'pointer',
                    opacity: loading ? 0.6 : 1
                  }}
                >
                  {loading ? 'Loading...' : 'Load More'}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};
