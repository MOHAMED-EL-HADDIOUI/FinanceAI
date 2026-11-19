import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Types
export interface DashboardWidget {
  id: string;
  dashboard_id: string;
  widget_type: 'metric' | 'chart' | 'table' | 'heatmap' | 'list';
  title: string;
  config: {
    metric?: string;
    chart_type?: 'line' | 'bar' | 'pie' | 'area' | 'doughnut';
    data_source?: string;
    filters?: Record<string, any>;
    refresh_interval?: number;
    [key: string]: any;
  };
  position: {
    x: number;
    y: number;
    w: number;
    h: number;
  };
  created_at: string;
  updated_at: string;
}

export interface DashboardConfig {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  layout: 'grid' | 'masonry' | 'free';
  is_default: boolean;
  is_shared: boolean;
  shared_with?: string[];
  settings: {
    columns?: number;
    gap?: number;
    refresh_interval?: number;
    theme?: 'light' | 'dark' | 'auto';
    [key: string]: any;
  };
  widgets?: DashboardWidget[];
  created_at: string;
  updated_at: string;
}

interface DashboardState {
  dashboards: DashboardConfig[];
  currentDashboard: DashboardConfig | null;
  widgets: DashboardWidget[];
  loading: boolean;
  error: string | null;
}

export const useDashboard = () => {
  const [state, setState] = useState<DashboardState>({
    dashboards: [],
    currentDashboard: null,
    widgets: [],
    loading: false,
    error: null,
  });

  // Create dashboard
  const createDashboard = useCallback(async (data: {
    name: string;
    description?: string;
    layout?: 'grid' | 'masonry' | 'free';
    is_default?: boolean;
    settings?: Record<string, any>;
  }) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DashboardConfig>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards`,
        data,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        dashboards: [...prev.dashboards, response.data],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to create dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // List dashboards
  const listDashboards = useCallback(async (includeShared = true) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<{ dashboards: DashboardConfig[] }>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards`,
        {
          params: { include_shared: includeShared },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({
        ...prev,
        dashboards: response.data.dashboards,
        loading: false,
      }));
      return response.data.dashboards;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to list dashboards';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get dashboard
  const getDashboard = useCallback(async (dashboardId: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<DashboardConfig>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/${dashboardId}`,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentDashboard: response.data,
        widgets: response.data.widgets || [],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to get dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Update dashboard
  const updateDashboard = useCallback(async (
    dashboardId: string,
    updates: Partial<DashboardConfig>
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.put<DashboardConfig>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/${dashboardId}`,
        updates,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentDashboard: response.data,
        dashboards: prev.dashboards.map(d => 
          d.id === dashboardId ? response.data : d
        ),
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to update dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Delete dashboard
  const deleteDashboard = useCallback(async (dashboardId: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      await axios.delete(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/${dashboardId}`,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        dashboards: prev.dashboards.filter(d => d.id !== dashboardId),
        currentDashboard: prev.currentDashboard?.id === dashboardId ? null : prev.currentDashboard,
        loading: false,
      }));
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to delete dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get default dashboard
  const getDefaultDashboard = useCallback(async () => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<DashboardConfig>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/default/get`,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentDashboard: response.data,
        widgets: response.data.widgets || [],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to get default dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Create default dashboard
  const createDefaultDashboard = useCallback(async () => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DashboardConfig>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/default/create`,
        {},
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentDashboard: response.data,
        widgets: response.data.widgets || [],
        dashboards: [...prev.dashboards, response.data],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to create default dashboard';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Add widget
  const addWidget = useCallback(async (
    dashboardId: string,
    widget: Omit<DashboardWidget, 'id' | 'dashboard_id' | 'created_at' | 'updated_at'>
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DashboardWidget>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/${dashboardId}/widgets`,
        widget,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        widgets: [...prev.widgets, response.data],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to add widget';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // List widgets
  const listWidgets = useCallback(async (dashboardId: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<{ widgets: DashboardWidget[] }>(
        `${API_BASE}/api/v1/analytics/advanced/dashboards/${dashboardId}/widgets`,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        widgets: response.data.widgets,
        loading: false,
      }));
      return response.data.widgets;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to list widgets';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Update widget
  const updateWidget = useCallback(async (
    widgetId: string,
    updates: Partial<DashboardWidget>
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.put<DashboardWidget>(
        `${API_BASE}/api/v1/analytics/advanced/widgets/${widgetId}`,
        updates,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        widgets: prev.widgets.map(w => w.id === widgetId ? response.data : w),
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to update widget';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Delete widget
  const deleteWidget = useCallback(async (widgetId: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      await axios.delete(
        `${API_BASE}/api/v1/analytics/advanced/widgets/${widgetId}`,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        widgets: prev.widgets.filter(w => w.id !== widgetId),
        loading: false,
      }));
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to delete widget';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Bulk update widget positions
  const updateWidgetPositions = useCallback(async (
    updates: Array<{ widget_id: string; position: { x: number; y: number; w: number; h: number } }>
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<{ widgets: DashboardWidget[] }>(
        `${API_BASE}/api/v1/analytics/advanced/widgets/bulk-update`,
        { updates },
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        widgets: response.data.widgets,
        loading: false,
      }));
      return response.data.widgets;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to update positions';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Clear error
  const clearError = useCallback(() => {
    setState(prev => ({ ...prev, error: null }));
  }, []);

  // Load dashboards on mount
  useEffect(() => {
    listDashboards();
  }, [listDashboards]);

  return {
    ...state,
    createDashboard,
    listDashboards,
    getDashboard,
    updateDashboard,
    deleteDashboard,
    getDefaultDashboard,
    createDefaultDashboard,
    addWidget,
    listWidgets,
    updateWidget,
    deleteWidget,
    updateWidgetPositions,
    clearError,
  };
};
