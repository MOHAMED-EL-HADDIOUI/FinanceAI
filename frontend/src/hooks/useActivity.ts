import { useState, useEffect, useCallback } from 'react';
import { api } from '../lib/api';

export interface ActivityEvent {
  id: string;
  event_type: string;
  user_id: string;
  document_id?: string;
  organization_id?: string;
  metadata: Record<string, any>;
  created_at: string;
  user?: {
    id: string;
    email: string;
    full_name?: string;
  };
}

export interface ActivityStats {
  total_events: number;
  events_today: number;
  active_users: number;
  event_types: Record<string, number>;
}

interface UseActivityOptions {
  documentId?: string;
  userId?: string;
  organizationId?: string;
  limit?: number;
  eventTypes?: string[];
  autoRefresh?: boolean;
  refreshInterval?: number;
}

interface UseActivityReturn {
  activities: ActivityEvent[];
  stats: ActivityStats | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  loadMore: () => Promise<void>;
  hasMore: boolean;
}

export const useActivity = (options: UseActivityOptions = {}): UseActivityReturn => {
  const {
    documentId,
    userId,
    organizationId,
    limit = 50,
    eventTypes,
    autoRefresh = false,
    refreshInterval = 30000,
  } = options;

  const [activities, setActivities] = useState<ActivityEvent[]>([]);
  const [stats, setStats] = useState<ActivityStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(true);
  const [offset, setOffset] = useState(0);

  const fetchActivities = useCallback(async (reset: boolean = false) => {
    try {
      setLoading(true);
      setError(null);

      const currentOffset = reset ? 0 : offset;
      let endpoint = '/api/v1/activity';
      const params: Record<string, any> = {
        limit,
        offset: currentOffset,
      };

      // Use specific endpoint if available
      if (documentId) {
        endpoint = `/api/v1/activity/document/${documentId}`;
      } else if (userId) {
        endpoint = `/api/v1/activity/user/${userId}`;
      } else if (organizationId) {
        params.organization_id = organizationId;
      }

      if (eventTypes && eventTypes.length > 0) {
        params.event_types = eventTypes.join(',');
      }

      const response = await api.get(endpoint, { params });
      const newActivities = response.data;

      if (reset) {
        setActivities(newActivities);
        setOffset(limit);
      } else {
        setActivities(prev => [...prev, ...newActivities]);
        setOffset(prev => prev + limit);
      }

      setHasMore(newActivities.length === limit);
    } catch (err: any) {
      console.error('Failed to fetch activities:', err);
      setError(err.response?.data?.detail || 'Failed to load activities');
    } finally {
      setLoading(false);
    }
  }, [documentId, userId, organizationId, limit, offset, eventTypes]);

  const fetchStats = useCallback(async () => {
    try {
      const params: Record<string, any> = {};
      if (documentId) params.document_id = documentId;
      if (userId) params.user_id = userId;
      if (organizationId) params.organization_id = organizationId;

      const response = await api.get('/api/v1/activity/stats', { params });
      setStats(response.data);
    } catch (err) {
      console.error('Failed to fetch activity stats:', err);
    }
  }, [documentId, userId, organizationId]);

  const refresh = useCallback(async () => {
    setOffset(0);
    await Promise.all([fetchActivities(true), fetchStats()]);
  }, [fetchActivities, fetchStats]);

  const loadMore = useCallback(async () => {
    if (!loading && hasMore) {
      await fetchActivities(false);
    }
  }, [loading, hasMore, fetchActivities]);

  // Initial load
  useEffect(() => {
    refresh();
  }, [documentId, userId, organizationId, eventTypes?.join(',')]);

  // Auto-refresh
  useEffect(() => {
    if (!autoRefresh) return;

    const interval = setInterval(() => {
      refresh();
    }, refreshInterval);

    return () => clearInterval(interval);
  }, [autoRefresh, refreshInterval, refresh]);

  return {
    activities,
    stats,
    loading,
    error,
    refresh,
    loadMore,
    hasMore,
  };
};

// Helper hook for real-time activity updates via WebSocket
export const useRealtimeActivity = (
  documentId?: string,
  organizationId?: string
) => {
  const [recentActivity, setRecentActivity] = useState<ActivityEvent | null>(null);

  useEffect(() => {
    // This will integrate with useWebSocket
    // When a new activity event comes through WebSocket, update recentActivity
    const handleActivityEvent = (event: ActivityEvent) => {
      setRecentActivity(event);
      
      // Clear after 5 seconds
      setTimeout(() => {
        setRecentActivity(null);
      }, 5000);
    };

    // WebSocket integration will be added when useWebSocket sends activity events
    // For now, this is a placeholder

    return () => {
      // Cleanup
    };
  }, [documentId, organizationId]);

  return recentActivity;
};

// Activity formatting utilities
export const formatActivityMessage = (activity: ActivityEvent): string => {
  const userName = activity.user?.full_name || activity.user?.email || 'Someone';
  const metadata = activity.metadata || {};

  switch (activity.event_type) {
    case 'document_created':
      return `${userName} created a document`;
    case 'document_updated':
      return `${userName} updated the document`;
    case 'document_deleted':
      return `${userName} deleted a document`;
    case 'document_shared':
      return `${userName} shared the document with ${metadata.recipient_email || 'others'}`;
    case 'comment_created':
      return `${userName} added a comment`;
    case 'comment_updated':
      return `${userName} edited a comment`;
    case 'comment_deleted':
      return `${userName} deleted a comment`;
    case 'user_joined':
      return `${userName} joined the document`;
    case 'user_left':
      return `${userName} left the document`;
    case 'export_completed':
      return `${userName} exported to ${metadata.format || 'unknown format'}`;
    case 'version_created':
      return `${userName} created version ${metadata.version_number || ''}`;
    default:
      return `${userName} performed ${activity.event_type}`;
  }
};

export const getActivityIcon = (eventType: string): string => {
  const icons: Record<string, string> = {
    document_created: '📄',
    document_updated: '✏️',
    document_deleted: '🗑️',
    document_shared: '🔗',
    comment_created: '💬',
    comment_updated: '✏️',
    comment_deleted: '🗑️',
    user_joined: '👋',
    user_left: '👋',
    export_completed: '📤',
    version_created: '🏷️',
  };

  return icons[eventType] || '📌';
};

export const getActivityColor = (eventType: string): string => {
  const colors: Record<string, string> = {
    document_created: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    document_updated: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
    document_deleted: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
    document_shared: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200',
    comment_created: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    comment_updated: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    comment_deleted: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
    user_joined: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    user_left: 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200',
    export_completed: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200',
    version_created: 'bg-teal-100 text-teal-800 dark:bg-teal-900 dark:text-teal-200',
  };

  return colors[eventType] || 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200';
};
