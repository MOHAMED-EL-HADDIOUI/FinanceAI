import { useState, useCallback, useEffect } from 'react';
import axios from 'axios';
import type { SearchFilters } from './useSearch';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface SavedSearch {
  id: number;
  name: string;
  description?: string;
  query: string;
  mode: 'keyword' | 'semantic' | 'hybrid';
  filters: SearchFilters;
  is_favorite: boolean;
  created_at: string;
  updated_at: string;
  last_executed?: string;
  execution_count: number;
  alert?: SearchAlert;
}

export interface SearchAlert {
  id: number;
  frequency: 'instant' | 'daily' | 'weekly';
  enabled: boolean;
  last_triggered?: string;
  created_at: string;
}

export interface CreateSavedSearchRequest {
  name: string;
  description?: string;
  query: string;
  mode: 'keyword' | 'semantic' | 'hybrid';
  filters: SearchFilters;
  is_favorite?: boolean;
}

export interface CreateAlertRequest {
  frequency: 'instant' | 'daily' | 'weekly';
}

export const useSavedSearches = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedSearches, setSavedSearches] = useState<SavedSearch[]>([]);

  const fetchSavedSearches = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await axios.get<SavedSearch[]>(
        `${API_BASE}/api/search/saved`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setSavedSearches(response.data);
      return response.data;
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to fetch saved searches';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const createSavedSearch = useCallback(async (data: CreateSavedSearchRequest) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await axios.post<SavedSearch>(
        `${API_BASE}/api/search/saved`,
        data,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setSavedSearches(prev => [...prev, response.data]);
      return response.data;
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to create saved search';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const updateSavedSearch = useCallback(async (
    id: number,
    updates: Partial<CreateSavedSearchRequest>
  ) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await axios.put<SavedSearch>(
        `${API_BASE}/api/search/saved/${id}`,
        updates,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setSavedSearches(prev =>
        prev.map(s => (s.id === id ? response.data : s))
      );
      return response.data;
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to update saved search';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const deleteSavedSearch = useCallback(async (id: number) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      await axios.delete(
        `${API_BASE}/api/search/saved/${id}`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      setSavedSearches(prev => prev.filter(s => s.id !== id));
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to delete saved search';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const executeSavedSearch = useCallback(async (id: number, page: number = 1, perPage: number = 20) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API_BASE}/api/search/saved/${id}/execute`,
        { page, per_page: perPage },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      return response.data;
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to execute saved search';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const createAlert = useCallback(async (searchId: number, data: CreateAlertRequest) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      const response = await axios.post<SearchAlert>(
        `${API_BASE}/api/search/saved/${searchId}/alert`,
        data,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      // Update the saved search with the new alert
      setSavedSearches(prev =>
        prev.map(s => (s.id === searchId ? { ...s, alert: response.data } : s))
      );
      return response.data;
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to create alert';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const disableAlert = useCallback(async (searchId: number) => {
    setLoading(true);
    setError(null);

    try {
      const token = localStorage.getItem('token');
      await axios.delete(
        `${API_BASE}/api/search/saved/${searchId}/alert`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      // Remove the alert from the saved search
      setSavedSearches(prev =>
        prev.map(s => (s.id === searchId ? { ...s, alert: undefined } : s))
      );
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to disable alert';
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  // Auto-fetch on mount
  useEffect(() => {
    fetchSavedSearches();
  }, [fetchSavedSearches]);

  return {
    loading,
    error,
    savedSearches,
    fetchSavedSearches,
    createSavedSearch,
    updateSavedSearch,
    deleteSavedSearch,
    executeSavedSearch,
    createAlert,
    disableAlert,
  };
};
