/**
 * useSearch Hook
 * Phase 2B Week 4: Advanced Search & Filtering
 * 
 * State management for search functionality with:
 * - Full-text search with debouncing
 * - Advanced filtering
 * - Saved searches
 * - Search suggestions/autocomplete
 * - Analytics tracking
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { api as axios } from '@/lib/api';

// ============================================================================
// Types
// ============================================================================

export interface SearchFilters {
  date_range?: {
    field?: string;
    start?: string;
    end?: string;
    preset?: 'today' | 'this_week' | 'this_month' | 'last_7_days' | 'last_30_days' | 'last_90_days' | 'this_year';
  };
  authors?: string[];
  types?: string[];
  tags?: {
    values: string[];
    match: 'any' | 'all';
  };
  status?: string | string[];
  categories?: string[];
  languages?: string[];
  date_from?: string;
  date_to?: string;
  has_tables?: boolean;
  min_confidence?: number;
  workspace_id?: string;
  is_public?: boolean;
  has_comments?: boolean;
  has_insights?: boolean;
  word_count?: {
    min?: number;
    max?: number;
  };
  sentiment?: 'positive' | 'negative' | 'neutral' | 'mixed';
  quality_score?: {
    min?: number;
    max?: number;
  };
  topics?: string[];
}

export interface SearchResult {
  id: string;
  title: string;
  snippet: string;
  description?: string;
  document_type?: string;
  category?: string;
  language?: string;
  content_preview?: string;
  highlights?: string[];
  matched_chunks?: number;
  status: string;
  created_by: string;
  created_at: string;
  updated_at: string;
  tags: string[];
  relevance_score: number;
  word_count?: number;
  view_count: number;
  comment_count: number;
}

export interface SearchResponse {
  results: SearchResult[];
  total: number;
  query: string;
  filters: SearchFilters;
  sort_by: string;
  limit: number;
  offset: number;
  execution_time_ms: number;
  has_more: boolean;
}

export interface SavedSearch {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  query_text: string;
  filters: SearchFilters;
  sort_by: string;
  is_public: boolean;
  shared_with_team_id?: string;
  execution_count: number;
  last_executed_at?: string;
  created_at: string;
  updated_at: string;
}

export interface SearchSuggestion {
  query: string;
  source: 'popular' | 'history' | 'saved';
  execution_count?: number;
}

interface SearchState {
  // Search results
  results: SearchResult[];
  total: number;
  loading: boolean;
  error: string | null;
  
  // Query state
  query: string;
  filters: SearchFilters;
  sortBy: 'relevance' | 'date' | 'title' | 'quality';
  
  // Pagination
  currentPage: number;
  pageSize: number;
  hasMore: boolean;
  
  // Performance
  executionTimeMs: number;
  
  // Suggestions
  suggestions: string[];
  suggestionsLoading: boolean;
  
  // Saved searches
  savedSearches: SavedSearch[];
  savedSearchesLoading: boolean;
  
  // Analytics
  searchId: string | null;
}

// ============================================================================
// Hook
// ============================================================================

export const useSearch = () => {
  const [state, setState] = useState<SearchState>({
    results: [],
    total: 0,
    loading: false,
    error: null,
    query: '',
    filters: {},
    sortBy: 'relevance',
    currentPage: 1,
    pageSize: 50,
    hasMore: false,
    executionTimeMs: 0,
    suggestions: [],
    suggestionsLoading: false,
    savedSearches: [],
    savedSearchesLoading: false,
    searchId: null,
  });
  
  // Debounce timer ref
  const debounceTimerRef = useRef<NodeJS.Timeout | null>(null);
  
  // Abort controller for canceling requests
  const abortControllerRef = useRef<AbortController | null>(null);
  
  // ============================================================================
  // Search Operations
  // ============================================================================
  
  /**
   * Execute search with current query and filters
   */
  const search = useCallback(async (
    query?: string,
    filters?: SearchFilters,
    sortBy?: typeof state.sortBy,
    page?: number
  ) => {
    const searchQuery = query !== undefined ? query : state.query;
    const searchFilters = filters !== undefined ? filters : state.filters;
    const searchSortBy = sortBy !== undefined ? sortBy : state.sortBy;
    const searchPage = page !== undefined ? page : state.currentPage;
    
    // Don't search if query is empty and no filters
    if (!searchQuery.trim() && Object.keys(searchFilters).length === 0) {
      setState(prev => ({
        ...prev,
        results: [],
        total: 0,
        error: null,
      }));
      return;
    }
    
    // Cancel previous request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    // Create new abort controller
    abortControllerRef.current = new AbortController();
    
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const offset = (searchPage - 1) * state.pageSize;
      
      const response = await axios.post<SearchResponse>(
        '/api/search',
        {
          query: searchQuery,
          filters: searchFilters,
          sort_by: searchSortBy,
          limit: state.pageSize,
          offset,
        },
        {
          signal: abortControllerRef.current.signal,
        }
      );
      
      setState(prev => ({
        ...prev,
        results: response.data.results,
        total: response.data.total,
        query: searchQuery,
        filters: searchFilters,
        sortBy: searchSortBy,
        currentPage: searchPage,
        hasMore: response.data.has_more,
        executionTimeMs: response.data.execution_time_ms,
        loading: false,
        searchId: response.data.results[0]?.id || null,
      }));
    } catch (error: any) {
      if (error.name === 'AbortError' || error.code === 'ERR_CANCELED') {
        // Request was cancelled, ignore
        return;
      }
      
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.response?.data?.detail || 'Search failed',
      }));
    }
  }, [state.query, state.filters, state.sortBy, state.currentPage, state.pageSize]);
  
  /**
   * Search with debouncing for real-time search
   */
  const searchDebounced = useCallback((
    query: string,
    filters?: SearchFilters,
    debounceMs: number = 300
  ) => {
    // Update query immediately for UI responsiveness
    setState(prev => ({ ...prev, query }));
    
    // Clear existing timer
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }
    
    // Set new timer
    debounceTimerRef.current = setTimeout(() => {
      search(query, filters, undefined, 1);
    }, debounceMs);
  }, [search]);
  
  /**
   * Update filters and search
   */
  const updateFilters = useCallback((filters: SearchFilters) => {
    setState(prev => ({ ...prev, filters }));
    search(undefined, filters, undefined, 1);
  }, [search]);
  
  /**
   * Clear all filters
   */
  const clearFilters = useCallback(() => {
    updateFilters({});
  }, [updateFilters]);
  
  /**
   * Update sort order
   */
  const updateSortBy = useCallback((sortBy: typeof state.sortBy) => {
    search(undefined, undefined, sortBy, 1);
  }, [search]);
  
  /**
   * Go to specific page
   */
  const goToPage = useCallback((page: number) => {
    search(undefined, undefined, undefined, page);
  }, [search]);
  
  /**
   * Next page
   */
  const nextPage = useCallback(() => {
    if (state.hasMore) {
      goToPage(state.currentPage + 1);
    }
  }, [state.hasMore, state.currentPage, goToPage]);
  
  /**
   * Previous page
   */
  const prevPage = useCallback(() => {
    if (state.currentPage > 1) {
      goToPage(state.currentPage - 1);
    }
  }, [state.currentPage, goToPage]);
  
  // ============================================================================
  // Suggestions / Autocomplete
  // ============================================================================
  
  /**
   * Get search suggestions
   */
  const getSuggestions = useCallback(async (query: string) => {
    if (!query || query.length < 2) {
      setState(prev => ({ ...prev, suggestions: [] }));
      return;
    }
    
    setState(prev => ({ ...prev, suggestionsLoading: true }));
    
    try {
      const response = await axios.get<{ suggestions: string[]; query: string }>(
        '/api/search/suggestions',
        {
          params: { q: query, limit: 10 },
        }
      );
      
      setState(prev => ({
        ...prev,
        suggestions: response.data.suggestions,
        suggestionsLoading: false,
      }));
    } catch (error) {
      setState(prev => ({
        ...prev,
        suggestions: [],
        suggestionsLoading: false,
      }));
    }
  }, []);
  
  /**
   * Get suggestions with debouncing
   */
  const getSuggestionsDebounced = useCallback((query: string, debounceMs: number = 200) => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }
    
    debounceTimerRef.current = setTimeout(() => {
      getSuggestions(query);
    }, debounceMs);
  }, [getSuggestions]);
  
  // ============================================================================
  // Click Tracking
  // ============================================================================
  
  /**
   * Track click on search result
   */
  const trackClick = useCallback(async (documentId: string, position: number) => {
    if (!state.searchId) return;
    
    try {
      await axios.post('/api/search/track-click', {
        search_id: state.searchId,
        document_id: documentId,
        position,
      });
    } catch (error) {
      console.error('Failed to track click:', error);
    }
  }, [state.searchId]);
  
  // ============================================================================
  // Saved Searches
  // ============================================================================
  
  /**
   * Load saved searches
   */
  const loadSavedSearches = useCallback(async (includePublic: boolean = true) => {
    setState(prev => ({ ...prev, savedSearchesLoading: true }));
    
    try {
      const response = await axios.get<SavedSearch[]>(
        '/api/search/saved',
        {
          params: { include_public: includePublic },
        }
      );
      
      setState(prev => ({
        ...prev,
        savedSearches: response.data,
        savedSearchesLoading: false,
      }));
    } catch (error) {
      setState(prev => ({
        ...prev,
        savedSearchesLoading: false,
      }));
    }
  }, []);
  
  /**
   * Create saved search
   */
  const createSavedSearch = useCallback(async (
    name: string,
    description?: string,
    isPublic: boolean = false
  ) => {
    try {
      const response = await axios.post<SavedSearch>('/api/search/saved', {
        name,
        description,
        query_text: state.query,
        filters: state.filters,
        sort_by: state.sortBy,
        is_public: isPublic,
      });
      
      setState(prev => ({
        ...prev,
        savedSearches: [response.data, ...prev.savedSearches],
      }));
      
      return response.data;
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Failed to save search');
    }
  }, [state.query, state.filters, state.sortBy]);
  
  /**
   * Execute saved search
   */
  const executeSavedSearch = useCallback(async (savedSearchId: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await axios.post<SearchResponse>(
        `/api/search/saved/${savedSearchId}/execute`,
        null,
        {
          params: {
            limit: state.pageSize,
            offset: 0,
          },
        }
      );
      
      setState(prev => ({
        ...prev,
        results: response.data.results,
        total: response.data.total,
        query: response.data.query,
        filters: response.data.filters,
        sortBy: response.data.sort_by as typeof state.sortBy,
        currentPage: 1,
        hasMore: response.data.has_more,
        executionTimeMs: response.data.execution_time_ms,
        loading: false,
      }));
    } catch (error: any) {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error.response?.data?.detail || 'Failed to execute saved search',
      }));
    }
  }, [state.pageSize]);
  
  /**
   * Delete saved search
   */
  const deleteSavedSearch = useCallback(async (savedSearchId: string) => {
    try {
      await axios.delete(`/api/search/saved/${savedSearchId}`);
      
      setState(prev => ({
        ...prev,
        savedSearches: prev.savedSearches.filter(s => s.id !== savedSearchId),
      }));
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Failed to delete saved search');
    }
  }, []);
  
  /**
   * Update saved search
   */
  const updateSavedSearch = useCallback(async (
    savedSearchId: string,
    updates: Partial<SavedSearch>
  ) => {
    try {
      const response = await axios.put<SavedSearch>(
        `/api/search/saved/${savedSearchId}`,
        updates
      );
      
      setState(prev => ({
        ...prev,
        savedSearches: prev.savedSearches.map(s =>
          s.id === savedSearchId ? response.data : s
        ),
      }));
      
      return response.data;
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Failed to update saved search');
    }
  }, []);
  
  // ============================================================================
  // Cleanup
  // ============================================================================
  
  useEffect(() => {
    return () => {
      // Cancel pending requests on unmount
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      
      // Clear debounce timer
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }
    };
  }, []);
  
  // ============================================================================
  // Return
  // ============================================================================
  
  return {
    // State
    results: state.results,
    total: state.total,
    loading: state.loading,
    error: state.error,
    query: state.query,
    filters: state.filters,
    sortBy: state.sortBy,
    currentPage: state.currentPage,
    pageSize: state.pageSize,
    hasMore: state.hasMore,
    executionTimeMs: state.executionTimeMs,
    suggestions: state.suggestions,
    suggestionsLoading: state.suggestionsLoading,
    savedSearches: state.savedSearches,
    savedSearchesLoading: state.savedSearchesLoading,
    
    // Search operations
    search,
    searchDebounced,
    updateFilters,
    clearFilters,
    updateSortBy,
    goToPage,
    nextPage,
    prevPage,
    
    // Suggestions
    getSuggestions,
    getSuggestionsDebounced,
    
    // Click tracking
    trackClick,
    
    // Saved searches
    loadSavedSearches,
    createSavedSearch,
    executeSavedSearch,
    deleteSavedSearch,
    updateSavedSearch,
  };
};

export default useSearch;
