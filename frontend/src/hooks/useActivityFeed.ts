/**
 * Activity Feed Hook
 * 
 * Provides unified activity feed with filtering, search, and pagination.
 */

import { useState, useCallback, useEffect } from 'react';
import { api } from '../lib/api';

export interface ActivityEvent {
  id: string;
  organization_id: string;
  event_type: string;
  actor_id: string | null;
  resource_type: string | null;
  resource_id: string | null;
  metadata: Record<string, any>;
  created_at: string;
  display_text?: string;
}

export interface FeedFilters {
  event_types?: string[];
  actor_ids?: string[];
  resource_types?: string[];
  search_term?: string;
  start_date?: string;
  end_date?: string;
  has_mentions?: boolean;
  is_important?: boolean;
}

export interface UnifiedFeedResponse {
  events: ActivityEvent[];
  total: number;
  has_more: boolean;
  filters_applied: FeedFilters;
  page: {
    limit: number;
    offset: number;
    count: number;
  };
}

export interface TimelineEvent {
  id: string;
  timestamp: string;
  event_type: string;
  actor_id: string | null;
  resource_type: string | null;
  resource_id: string | null;
  metadata: Record<string, any>;
  display_text: string;
}

export interface UseActivityFeedOptions {
  organizationId: string;
  userId?: string;
  initialFilters?: FeedFilters;
  limit?: number;
  autoLoad?: boolean;
}

export interface UseActivityFeedReturn {
  // State
  feed: ActivityEvent[];
  total: number;
  hasMore: boolean;
  appliedFilters: FeedFilters;
  loading: boolean;
  error: Error | null;
  
  // Actions
  loadFeed: (offset?: number) => Promise<void>;
  loadMore: () => Promise<void>;
  applyFilters: (filters: FeedFilters) => Promise<void>;
  clearFilters: () => Promise<void>;
  refresh: () => Promise<void>;
  searchActivities: (term: string, fields?: string[]) => Promise<ActivityEvent[]>;
  getTimeline: (resourceType: string, resourceId: string, includeRelated?: boolean) => Promise<TimelineEvent[]>;
}

export const useActivityFeed = (
  options: UseActivityFeedOptions
): UseActivityFeedReturn => {
  const {
    organizationId,
    userId,
    initialFilters = {},
    limit = 50,
    autoLoad = true
  } = options;

  // State
  const [feed, setFeed] = useState<ActivityEvent[]>([]);
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [appliedFilters, setAppliedFilters] = useState<FeedFilters>(initialFilters);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [currentOffset, setCurrentOffset] = useState(0);

  /**
   * Load feed with current filters and offset
   */
  const loadFeed = useCallback(async (offset: number = 0) => {
    setLoading(true);
    setError(null);

    try {
      const params: any = {
        organization_id: organizationId,
        limit,
        offset
      };

      if (userId) {
        params.user_id = userId;
      }

      const response = await api.post<UnifiedFeedResponse>(
        '/activity-feed/unified',
        {
          ...params,
          filters: appliedFilters
        }
      );

      if (offset === 0) {
        // Fresh load
        setFeed(response.data.events);
      } else {
        // Append for pagination
        setFeed(prev => [...prev, ...response.data.events]);
      }

      setTotal(response.data.total);
      setHasMore(response.data.has_more);
      setCurrentOffset(offset);
    } catch (err) {
      console.error('Failed to load activity feed:', err);
      setError(err instanceof Error ? err : new Error('Failed to load feed'));
    } finally {
      setLoading(false);
    }
  }, [organizationId, userId, appliedFilters, limit]);

  /**
   * Load next page of feed
   */
  const loadMore = useCallback(async () => {
    if (!hasMore || loading) return;
    
    const nextOffset = currentOffset + limit;
    await loadFeed(nextOffset);
  }, [hasMore, loading, currentOffset, limit, loadFeed]);

  /**
   * Apply new filters and reload feed
   */
  const applyFilters = useCallback(async (filters: FeedFilters) => {
    setAppliedFilters(filters);
    setCurrentOffset(0);
    
    // Load will be triggered by useEffect watching appliedFilters
  }, []);

  /**
   * Clear all filters
   */
  const clearFilters = useCallback(async () => {
    setAppliedFilters({});
    setCurrentOffset(0);
  }, []);

  /**
   * Refresh feed from start
   */
  const refresh = useCallback(async () => {
    setCurrentOffset(0);
    await loadFeed(0);
  }, [loadFeed]);

  /**
   * Search activities by term
   */
  const searchActivities = useCallback(async (
    term: string,
    fields?: string[]
  ): Promise<ActivityEvent[]> => {
    try {
      const params: any = {
        organization_id: organizationId,
        search_term: term,
        limit
      };

      if (fields && fields.length > 0) {
        params.search_fields = fields;
      }

      const response = await api.get<ActivityEvent[]>('/activity-feed/search', {
        params
      });

      return response.data;
    } catch (err) {
      console.error('Search failed:', err);
      throw err;
    }
  }, [organizationId, limit]);

  /**
   * Get timeline view for resource
   */
  const getTimeline = useCallback(async (
    resourceType: string,
    resourceId: string,
    includeRelated: boolean = true
  ): Promise<TimelineEvent[]> => {
    try {
      const response = await api.get<TimelineEvent[]>(
        `/activity-feed/timeline/${resourceType}/${resourceId}`,
        {
          params: {
            organization_id: organizationId,
            include_related: includeRelated
          }
        }
      );

      return response.data;
    } catch (err) {
      console.error('Failed to get timeline:', err);
      throw err;
    }
  }, [organizationId]);

  // Auto-load on mount and filter changes
  useEffect(() => {
    if (autoLoad) {
      loadFeed(0);
    }
  }, [autoLoad, appliedFilters]);

  return {
    // State
    feed,
    total,
    hasMore,
    appliedFilters,
    loading,
    error,
    
    // Actions
    loadFeed,
    loadMore,
    applyFilters,
    clearFilters,
    refresh,
    searchActivities,
    getTimeline
  };
};

/**
 * Hook for managing feed filters
 */
export interface UseFilterOptions {
  initialFilters?: FeedFilters;
  onFiltersChange?: (filters: FeedFilters) => void;
}

export const useActivityFilters = (options: UseFilterOptions = {}) => {
  const { initialFilters = {}, onFiltersChange } = options;
  
  const [filters, setFilters] = useState<FeedFilters>(initialFilters);

  const updateFilter = useCallback((key: keyof FeedFilters, value: any) => {
    setFilters(prev => {
      const newFilters = { ...prev, [key]: value };
      onFiltersChange?.(newFilters);
      return newFilters;
    });
  }, [onFiltersChange]);

  const removeFilter = useCallback((key: keyof FeedFilters) => {
    setFilters(prev => {
      const { [key]: _, ...rest } = prev;
      onFiltersChange?.(rest);
      return rest;
    });
  }, [onFiltersChange]);

  const clearAll = useCallback(() => {
    setFilters({});
    onFiltersChange?.({});
  }, [onFiltersChange]);

  const hasActiveFilters = Object.keys(filters).length > 0;

  return {
    filters,
    updateFilter,
    removeFilter,
    clearAll,
    hasActiveFilters
  };
};
