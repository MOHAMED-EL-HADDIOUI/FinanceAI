/**
 * useInsights Hook
 * 
 * State management for AI-powered document insights:
 * - Summary generation
 * - Sentiment analysis
 * - Topic extraction
 * - Writing suggestions
 * - Quality metrics
 * 
 * Features:
 * - Automatic caching
 * - Loading states
 * - Error handling
 * - Real-time updates
 */

import { useState, useEffect, useCallback } from 'react';
import { api as axios } from '@/lib/api';

// Types

export interface Summary {
  short: string;
  medium: string;
  long: string;
  key_points: string[];
}

export interface Sentiment {
  score: number; // -1 to 1
  label: 'positive' | 'neutral' | 'negative';
  confidence: number; // 0 to 1
  tone: string;
  emotions: {
    joy: number;
    anger: number;
    sadness: number;
    fear: number;
    surprise: number;
  };
}

export interface Topics {
  topics: string[];
  categories: string[];
  entities: {
    people: string[];
    places: string[];
    organizations: string[];
  };
  keywords: string[];
}

export interface Quality {
  overall_score: number; // 0-100
  readability_score: number;
  complexity_score: number;
  completeness_score: number;
  seo_score: number;
  engagement_score: number;
}

export interface Statistics {
  word_count: number;
  sentence_count: number;
  paragraph_count: number;
  reading_time_minutes: number;
  avg_sentence_length: number;
  vocabulary_richness: number;
}

export interface Suggestion {
  id: string;
  type: 'grammar' | 'style' | 'readability' | 'vocabulary';
  severity: 'error' | 'warning' | 'info';
  category?: string;
  original_text: string;
  suggested_text?: string;
  explanation?: string;
  position: {
    start: number;
    end: number;
    line?: number;
  };
  status: {
    applied: boolean;
    dismissed: boolean;
    applied_at?: string;
    dismissed_at?: string;
  };
  confidence?: number;
  impact_score?: number;
  created_at: string;
}

export interface DocumentInsight {
  id: string;
  document_id: string;
  summary: Summary;
  sentiment: Sentiment;
  topics: Topics;
  quality: Quality;
  statistics: Statistics;
  meta: {
    analyzed_at: string;
    expires_at: string;
    model_version: string;
    processing_time_ms: number;
    is_expired: boolean;
  };
}

export interface TopicTag {
  id: string;
  name: string;
  slug: string;
  description?: string;
  category?: string;
  color?: string;
  icon?: string;
  statistics: {
    document_count: number;
    trending_score: number;
    last_used_at?: string;
  };
  source: string;
  created_at: string;
}

// Hook

interface UseInsightsOptions {
  documentId: string;
  content?: string;
  autoAnalyze?: boolean;
}

interface UseInsightsReturn {
  // Data
  insight: DocumentInsight | null;
  suggestions: Suggestion[];
  trendingTopics: TopicTag[];
  
  // Loading states
  loading: boolean;
  loadingSummary: boolean;
  loadingSentiment: boolean;
  loadingTopics: boolean;
  loadingSuggestions: boolean;
  loadingQuality: boolean;
  
  // Error states
  error: string | null;
  
  // Actions
  analyzeDocument: (content: string, forceRefresh?: boolean) => Promise<void>;
  generateSummary: (content: string, length?: 'short' | 'medium' | 'long') => Promise<Summary>;
  analyzeSentiment: (content: string) => Promise<Sentiment>;
  extractTopics: (content: string, maxTopics?: number) => Promise<Topics>;
  getSuggestions: (content: string, focus?: string) => Promise<Suggestion[]>;
  applySuggestion: (suggestionId: string) => Promise<void>;
  dismissSuggestion: (suggestionId: string) => Promise<void>;
  refreshInsights: (content: string) => Promise<void>;
  fetchTrendingTopics: (limit?: number) => Promise<void>;
}

const API_BASE = '/api/insights';

export const useInsights = ({
  documentId,
  content,
  autoAnalyze = false
}: UseInsightsOptions): UseInsightsReturn => {
  // State
  const [insight, setInsight] = useState<DocumentInsight | null>(null);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [trendingTopics, setTrendingTopics] = useState<TopicTag[]>([]);
  
  const [loading, setLoading] = useState(false);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [loadingSentiment, setLoadingSentiment] = useState(false);
  const [loadingTopics, setLoadingTopics] = useState(false);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [loadingQuality, setLoadingQuality] = useState(false);
  
  const [error, setError] = useState<string | null>(null);
  
  // Fetch cached insights
  const fetchInsight = useCallback(async () => {
    try {
      setError(null);
      const response = await axios.get(`${API_BASE}/document/${documentId}`);
      setInsight(response.data);
    } catch (err: any) {
      if (err.response?.status !== 404) {
        setError(err.response?.data?.detail || 'Failed to fetch insights');
      }
    }
  }, [documentId]);
  
  // Fetch suggestions
  const fetchSuggestions = useCallback(async () => {
    try {
      const response = await axios.get(`${API_BASE}/document/${documentId}/suggestions`);
      setSuggestions(response.data);
    } catch (err: any) {
      console.error('Failed to fetch suggestions:', err);
    }
  }, [documentId]);
  
  // Full document analysis
  const analyzeDocument = useCallback(async (content: string, forceRefresh = false) => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/analyze`, {
        document_id: documentId,
        content,
        force_refresh: forceRefresh
      });
      
      setInsight(response.data);
      
      // Fetch suggestions
      await fetchSuggestions();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Analysis failed');
      throw err;
    } finally {
      setLoading(false);
    }
  }, [documentId, fetchSuggestions]);
  
  // Generate summary
  const generateSummary = useCallback(async (
    content: string,
    length: 'short' | 'medium' | 'long' = 'medium'
  ): Promise<Summary> => {
    try {
      setLoadingSummary(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/summary`, {
        content,
        length
      });
      
      return response.data;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Summary generation failed');
      throw err;
    } finally {
      setLoadingSummary(false);
    }
  }, []);
  
  // Analyze sentiment
  const analyzeSentiment = useCallback(async (content: string): Promise<Sentiment> => {
    try {
      setLoadingSentiment(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/sentiment`, {
        content
      });
      
      return response.data;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Sentiment analysis failed');
      throw err;
    } finally {
      setLoadingSentiment(false);
    }
  }, []);
  
  // Extract topics
  const extractTopics = useCallback(async (
    content: string,
    maxTopics = 10
  ): Promise<Topics> => {
    try {
      setLoadingTopics(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/topics`, {
        content,
        max_topics: maxTopics
      });
      
      return response.data;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Topic extraction failed');
      throw err;
    } finally {
      setLoadingTopics(false);
    }
  }, []);
  
  // Get suggestions
  const getSuggestions = useCallback(async (
    content: string,
    focus = 'all'
  ): Promise<Suggestion[]> => {
    try {
      setLoadingSuggestions(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/suggestions`, {
        content,
        focus
      });
      
      return response.data;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Suggestion generation failed');
      throw err;
    } finally {
      setLoadingSuggestions(false);
    }
  }, []);
  
  // Apply suggestion
  const applySuggestion = useCallback(async (suggestionId: string) => {
    try {
      await axios.post(`${API_BASE}/suggestions/${suggestionId}/apply`);
      
      // Update local state
      setSuggestions(prev =>
        prev.map(s =>
          s.id === suggestionId
            ? { ...s, status: { ...s.status, applied: true, applied_at: new Date().toISOString() } }
            : s
        )
      );
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to apply suggestion');
      throw err;
    }
  }, []);
  
  // Dismiss suggestion
  const dismissSuggestion = useCallback(async (suggestionId: string) => {
    try {
      await axios.post(`${API_BASE}/suggestions/${suggestionId}/dismiss`);
      
      // Update local state
      setSuggestions(prev =>
        prev.map(s =>
          s.id === suggestionId
            ? { ...s, status: { ...s.status, dismissed: true, dismissed_at: new Date().toISOString() } }
            : s
        )
      );
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to dismiss suggestion');
      throw err;
    }
  }, []);
  
  // Refresh insights
  const refreshInsights = useCallback(async (content: string) => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await axios.post(`${API_BASE}/refresh/${documentId}`, content, {
        headers: { 'Content-Type': 'text/plain' }
      });
      
      setInsight(response.data.insight);
      await fetchSuggestions();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Refresh failed');
      throw err;
    } finally {
      setLoading(false);
    }
  }, [documentId, fetchSuggestions]);
  
  // Fetch trending topics
  const fetchTrendingTopics = useCallback(async (limit = 20) => {
    try {
      const response = await axios.get(`${API_BASE}/topics/trending`, {
        params: { limit }
      });
      setTrendingTopics(response.data);
    } catch (err: any) {
      console.error('Failed to fetch trending topics:', err);
    }
  }, []);
  
  // Auto-fetch on mount
  useEffect(() => {
    if (documentId) {
      fetchInsight();
      fetchSuggestions();
    }
  }, [documentId, fetchInsight, fetchSuggestions]);
  
  // Auto-analyze on content change
  useEffect(() => {
    if (autoAnalyze && content && !insight) {
      analyzeDocument(content);
    }
  }, [autoAnalyze, content, insight, analyzeDocument]);
  
  return {
    // Data
    insight,
    suggestions,
    trendingTopics,
    
    // Loading states
    loading,
    loadingSummary,
    loadingSentiment,
    loadingTopics,
    loadingSuggestions,
    loadingQuality,
    
    // Error
    error,
    
    // Actions
    analyzeDocument,
    generateSummary,
    analyzeSentiment,
    extractTopics,
    getSuggestions,
    applySuggestion,
    dismissSuggestion,
    refreshInsights,
    fetchTrendingTopics
  };
};

export default useInsights;
