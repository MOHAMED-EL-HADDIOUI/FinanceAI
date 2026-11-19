import React, { useRef, useEffect } from 'react';
import { useActivity, formatActivityMessage, getActivityIcon, getActivityColor } from '../../hooks/useActivity';

interface ActivityFeedProps {
  documentId?: string;
  userId?: string;
  organizationId?: string;
  limit?: number;
  autoRefresh?: boolean;
  refreshInterval?: number;
  showStats?: boolean;
  className?: string;
}

export const ActivityFeed: React.FC<ActivityFeedProps> = ({
  documentId,
  userId,
  organizationId,
  limit = 50,
  autoRefresh = true,
  refreshInterval = 30000,
  showStats = true,
  className = '',
}) => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const {
    activities,
    stats,
    loading,
    error,
    refresh,
    loadMore,
    hasMore,
  } = useActivity({
    documentId,
    userId,
    organizationId,
    limit,
    autoRefresh,
    refreshInterval,
  });

  const handleScroll = () => {
    if (!scrollRef.current || loading || !hasMore) return;

    const { scrollTop, scrollHeight, clientHeight } = scrollRef.current;
    if (scrollTop + clientHeight >= scrollHeight - 100) {
      loadMore();
    }
  };

  const formatTimestamp = (timestamp: string): string => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffSeconds = Math.floor(diffMs / 1000);
    const diffMinutes = Math.floor(diffSeconds / 60);
    const diffHours = Math.floor(diffMinutes / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffSeconds < 60) return 'just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;

    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined,
    });
  };

  if (error) {
    return (
      <div className={`p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg ${className}`}>
        <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
        <button
          onClick={refresh}
          className="mt-2 text-sm font-medium text-red-600 dark:text-red-400 hover:underline"
        >
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
          Activity Feed
        </h2>
        <button
          onClick={refresh}
          disabled={loading}
          className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors disabled:opacity-50"
          title="Refresh"
        >
          <svg
            className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
        </button>
      </div>

      {/* Stats */}
      {showStats && stats && (
        <div className="grid grid-cols-3 gap-4 p-4 bg-gray-50 dark:bg-gray-800/50 border-b border-gray-200 dark:border-gray-700">
          <div className="text-center">
            <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
              {stats.total_events}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">Total</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
              {stats.events_today}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">Today</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
              {stats.active_users}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">Active Users</p>
          </div>
        </div>
      )}

      {/* Activity List */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto"
      >
        {activities.length === 0 && !loading ? (
          <div className="flex items-center justify-center h-full p-8 text-center">
            <div>
              <div className="text-4xl mb-2">📋</div>
              <p className="text-gray-500 dark:text-gray-400">No activity yet</p>
            </div>
          </div>
        ) : (
          <div className="divide-y divide-gray-200 dark:divide-gray-700">
            {activities.map((activity) => (
              <div
                key={activity.id}
                className="p-4 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
              >
                <div className="flex items-start gap-3">
                  {/* Icon */}
                  <div
                    className={`
                      w-8 h-8 rounded-lg flex items-center justify-center text-sm
                      ${getActivityColor(activity.event_type)}
                    `}
                  >
                    {getActivityIcon(activity.event_type)}
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-900 dark:text-gray-100">
                      {formatActivityMessage(activity)}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                      {formatTimestamp(activity.created_at)}
                    </p>

                    {/* Metadata */}
                    {activity.metadata && Object.keys(activity.metadata).length > 0 && (
                      <div className="mt-2 text-xs text-gray-600 dark:text-gray-400">
                        {activity.metadata.comment_text && (
                          <p className="italic line-clamp-2">
                            "{activity.metadata.comment_text}"
                          </p>
                        )}
                        {activity.metadata.changes && (
                          <p>
                            {activity.metadata.changes} change{activity.metadata.changes > 1 ? 's' : ''}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}

            {/* Loading indicator */}
            {loading && (
              <div className="p-4 text-center">
                <div className="inline-block w-6 h-6 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin" />
              </div>
            )}

            {/* Load more indicator */}
            {!loading && hasMore && activities.length > 0 && (
              <div className="p-4 text-center">
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Scroll to load more
                </p>
              </div>
            )}

            {/* End indicator */}
            {!loading && !hasMore && activities.length > 0 && (
              <div className="p-4 text-center">
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  That's all the activity
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

interface ActivityItemProps {
  icon: string;
  color: string;
  message: string;
  timestamp: string;
  metadata?: React.ReactNode;
}

export const ActivityItem: React.FC<ActivityItemProps> = ({
  icon,
  color,
  message,
  timestamp,
  metadata,
}) => {
  return (
    <div className="flex items-start gap-3 p-3 hover:bg-gray-50 dark:hover:bg-gray-800/50 rounded-lg transition-colors">
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-sm ${color}`}>
        {icon}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-gray-900 dark:text-gray-100">{message}</p>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{timestamp}</p>
        {metadata && <div className="mt-2">{metadata}</div>}
      </div>
    </div>
  );
};

interface CompactActivityFeedProps {
  activities: any[];
  maxItems?: number;
  onViewAll?: () => void;
}

export const CompactActivityFeed: React.FC<CompactActivityFeedProps> = ({
  activities,
  maxItems = 5,
  onViewAll,
}) => {
  const recentActivities = activities.slice(0, maxItems);

  return (
    <div className="space-y-2">
      {recentActivities.map((activity) => (
        <div
          key={activity.id}
          className="flex items-center gap-2 text-sm p-2 rounded hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
        >
          <span className="text-lg">{getActivityIcon(activity.event_type)}</span>
          <span className="flex-1 truncate text-gray-900 dark:text-gray-100">
            {formatActivityMessage(activity)}
          </span>
          <span className="text-xs text-gray-500 dark:text-gray-400">
            {new Date(activity.created_at).toLocaleTimeString('en-US', {
              hour: 'numeric',
              minute: '2-digit',
            })}
          </span>
        </div>
      ))}

      {activities.length > maxItems && onViewAll && (
        <button
          onClick={onViewAll}
          className="w-full text-sm text-center text-blue-600 dark:text-blue-400 hover:underline py-2"
        >
          View all {activities.length} activities
        </button>
      )}
    </div>
  );
};
