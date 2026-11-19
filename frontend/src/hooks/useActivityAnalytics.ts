/**
 * Activity Analytics Hook
 * 
 * Provides activity analytics, user summaries, and export capabilities.
 */

import { useState, useCallback, useEffect } from 'react';
import { api } from '../lib/api';

export interface AnalyticsSummary {
  total_events: number;
  avg_per_day: number;
  unique_actors: number;
}

export interface EventTypeBreakdown {
  event_type: string;
  count: number;
}

export interface Contributor {
  actor_id: string;
  event_count: number;
}

export interface TimeSeriesPoint {
  period: string;
  count: number;
}

export interface ActivityAnalytics {
  period: {
    start: string;
    end: string;
    days: number;
  };
  summary: AnalyticsSummary;
  event_types: EventTypeBreakdown[];
  top_contributors: Contributor[];
  time_series: TimeSeriesPoint[];
}

export interface UserActivitySummary {
  user_id: string;
  period_days: number;
  total_events: number;
  avg_per_day: number;
  event_breakdown: EventTypeBreakdown[];
  recent_events: Array<{
    event_type: string;
    timestamp: string;
    resource_type: string | null;
  }>;
}

export interface UseActivityAnalyticsOptions {
  organizationId: string;
  startDate?: Date;
  endDate?: Date;
  groupBy?: 'day' | 'week' | 'month';
  autoLoad?: boolean;
}

export interface UseActivityAnalyticsReturn {
  // State
  analytics: ActivityAnalytics | null;
  loading: boolean;
  error: Error | null;
  
  // Actions
  loadAnalytics: (
    startDate?: Date,
    endDate?: Date,
    groupBy?: 'day' | 'week' | 'month'
  ) => Promise<void>;
  getUserSummary: (userId: string, days?: number) => Promise<UserActivitySummary>;
  exportFeed: (format: 'json' | 'csv', filters?: any, limit?: number) => Promise<void>;
  exportAnalyticsReport: (startDate?: Date, endDate?: Date) => Promise<void>;
  refresh: () => Promise<void>;
}

export const useActivityAnalytics = (
  options: UseActivityAnalyticsOptions
): UseActivityAnalyticsReturn => {
  const {
    organizationId,
    startDate: initialStartDate,
    endDate: initialEndDate,
    groupBy: initialGroupBy = 'day',
    autoLoad = true
  } = options;

  // State
  const [analytics, setAnalytics] = useState<ActivityAnalytics | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [currentParams, setCurrentParams] = useState({
    startDate: initialStartDate,
    endDate: initialEndDate,
    groupBy: initialGroupBy
  });

  /**
   * Load activity analytics
   */
  const loadAnalytics = useCallback(async (
    startDate?: Date,
    endDate?: Date,
    groupBy: 'day' | 'week' | 'month' = 'day'
  ) => {
    setLoading(true);
    setError(null);

    try {
      const params: any = {
        organization_id: organizationId,
        group_by: groupBy
      };

      if (startDate) {
        params.start_date = startDate.toISOString();
      }

      if (endDate) {
        params.end_date = endDate.toISOString();
      }

      const response = await api.get<ActivityAnalytics>(
        '/activity-feed/analytics',
        { params }
      );

      setAnalytics(response);
      setCurrentParams({ startDate, endDate, groupBy });
    } catch (err) {
      console.error('Failed to load analytics:', err);
      setError(err instanceof Error ? err : new Error('Failed to load analytics'));
    } finally {
      setLoading(false);
    }
  }, [organizationId]);

  /**
   * Get activity summary for specific user
   */
  const getUserSummary = useCallback(async (
    userId: string,
    days: number = 30
  ): Promise<UserActivitySummary> => {
    try {
      const response = await api.get<UserActivitySummary>(
        `/activity-feed/analytics/user/${userId}`,
        {
          params: {
            organization_id: organizationId,
            days
          }
        }
      );

      return response;
    } catch (err) {
      console.error('Failed to get user summary:', err);
      throw err;
    }
  }, [organizationId]);

  /**
   * Export activity feed
   */
  const exportFeed = useCallback(async (
    format: 'json' | 'csv',
    filters: any = {},
    limit: number = 1000
  ) => {
    try {
      const response = await fetch(
        `/api/activity-feed/export?organization_id=${organizationId}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          },
          body: JSON.stringify({
            format,
            filters,
            limit
          })
        }
      );

      if (!response.ok) {
        throw new Error('Export failed');
      }

      // Download file
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `activity_feed_${organizationId}.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Export failed:', err);
      throw err;
    }
  }, [organizationId]);

  /**
   * Export comprehensive analytics report
   */
  const exportAnalyticsReport = useCallback(async (
    startDate?: Date,
    endDate?: Date
  ) => {
    try {
      const params: any = {
        organization_id: organizationId
      };

      if (startDate) {
        params.start_date = startDate.toISOString();
      }

      if (endDate) {
        params.end_date = endDate.toISOString();
      }

      const queryString = new URLSearchParams(params).toString();
      
      const response = await fetch(
        `/api/activity-feed/export/analytics?${queryString}`,
        {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        }
      );

      if (!response.ok) {
        throw new Error('Analytics export failed');
      }

      // Download file
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `analytics_report_${organizationId}.json`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Analytics export failed:', err);
      throw err;
    }
  }, [organizationId]);

  /**
   * Refresh analytics with current parameters
   */
  const refresh = useCallback(async () => {
    await loadAnalytics(
      currentParams.startDate,
      currentParams.endDate,
      currentParams.groupBy
    );
  }, [loadAnalytics, currentParams]);

  // Auto-load on mount
  useEffect(() => {
    if (autoLoad) {
      loadAnalytics(initialStartDate, initialEndDate, initialGroupBy);
    }
  }, [autoLoad]);

  return {
    // State
    analytics,
    loading,
    error,
    
    // Actions
    loadAnalytics,
    getUserSummary,
    exportFeed,
    exportAnalyticsReport,
    refresh
  };
};

/**
 * Hook for chart data transformation
 */
export const useAnalyticsChartData = (analytics: ActivityAnalytics | null) => {
  const [chartData, setChartData] = useState<any>(null);

  useEffect(() => {
    if (!analytics) {
      setChartData(null);
      return;
    }

    // Transform time series for charting library
    const timeSeriesChart = {
      labels: analytics.time_series.map(point => {
        const date = new Date(point.period);
        return date.toLocaleDateString();
      }),
      datasets: [
        {
          label: 'Activity Events',
          data: analytics.time_series.map(point => point.count),
          borderColor: 'rgb(75, 192, 192)',
          backgroundColor: 'rgba(75, 192, 192, 0.2)',
          tension: 0.1
        }
      ]
    };

    // Transform event types for pie/bar chart
    const eventTypesChart = {
      labels: analytics.event_types.slice(0, 10).map(et => 
        et.event_type.split('.').pop()?.replace('_', ' ') || et.event_type
      ),
      datasets: [
        {
          label: 'Event Count',
          data: analytics.event_types.slice(0, 10).map(et => et.count),
          backgroundColor: [
            'rgba(255, 99, 132, 0.6)',
            'rgba(54, 162, 235, 0.6)',
            'rgba(255, 206, 86, 0.6)',
            'rgba(75, 192, 192, 0.6)',
            'rgba(153, 102, 255, 0.6)',
            'rgba(255, 159, 64, 0.6)',
            'rgba(199, 199, 199, 0.6)',
            'rgba(83, 102, 255, 0.6)',
            'rgba(255, 99, 255, 0.6)',
            'rgba(99, 255, 132, 0.6)'
          ]
        }
      ]
    };

    // Transform contributors for bar chart
    const contributorsChart = {
      labels: analytics.top_contributors.slice(0, 10).map(c => 
        c.actor_id.split('@')[0] || c.actor_id
      ),
      datasets: [
        {
          label: 'Events',
          data: analytics.top_contributors.slice(0, 10).map(c => c.event_count),
          backgroundColor: 'rgba(54, 162, 235, 0.6)',
          borderColor: 'rgba(54, 162, 235, 1)',
          borderWidth: 1
        }
      ]
    };

    setChartData({
      timeSeries: timeSeriesChart,
      eventTypes: eventTypesChart,
      contributors: contributorsChart
    });
  }, [analytics]);

  return chartData;
};
