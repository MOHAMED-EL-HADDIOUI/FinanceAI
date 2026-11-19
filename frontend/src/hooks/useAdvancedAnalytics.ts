import { useState, useEffect, useCallback } from 'react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Types
export interface EngagementScore {
  user_id: string;
  score: number;
  rank?: number;
  percentile?: number;
  breakdown: {
    documents_viewed: number;
    comments_made: number;
    mentions_given: number;
    reactions_given: number;
    documents_created: number;
    collaboration_frequency: number;
  };
  trend: {
    change_7d: number;
    change_30d: number;
    direction: 'up' | 'down' | 'stable';
  };
}

export interface DocumentPopularity {
  document_id: string;
  popularity_score: number;
  rank?: number;
  metrics: {
    total_views: number;
    unique_viewers: number;
    comments: number;
    mentions: number;
    reactions: number;
  };
  engagement_rate: number;
  trend: 'rising' | 'stable' | 'declining';
}

export interface TeamEngagementSummary {
  team_id: string;
  average_score: number;
  total_members: number;
  active_members: number;
  top_contributors: Array<{
    user_id: string;
    score: number;
    rank: number;
  }>;
  metrics: {
    total_documents: number;
    total_comments: number;
    total_mentions: number;
    total_reactions: number;
  };
  trends: {
    engagement_change_7d: number;
    activity_change_7d: number;
  };
}

export interface ForecastData {
  metric: string;
  predictions: Array<{
    date: string;
    predicted_value: number;
    confidence_lower: number;
    confidence_upper: number;
    confidence_level: number;
  }>;
  historical: Array<{
    date: string;
    actual_value: number;
  }>;
  model_info: {
    method: string;
    accuracy: number;
    rmse: number;
  };
}

export interface AnomalyData {
  timestamp: string;
  metric: string;
  value: number;
  expected_value: number;
  deviation: number;
  severity: 'low' | 'medium' | 'high';
  description: string;
}

export interface ActivityPattern {
  pattern_type: 'hourly' | 'daily' | 'weekly';
  distribution: Array<{
    period: string;
    count: number;
    percentage: number;
  }>;
  peak_periods: string[];
  insights: string[];
}

export interface CollaborationRecommendation {
  user_id: string;
  recommended_users: Array<{
    user_id: string;
    similarity_score: number;
    shared_interests: string[];
    potential_synergy: number;
  }>;
  recommended_documents: Array<{
    document_id: string;
    relevance_score: number;
    reason: string;
  }>;
  recommended_teams: Array<{
    team_id: string;
    fit_score: number;
    reason: string;
  }>;
}

interface AnalyticsState {
  userEngagement: EngagementScore | null;
  documentPopularity: DocumentPopularity | null;
  teamSummary: TeamEngagementSummary | null;
  forecast: ForecastData | null;
  anomalies: AnomalyData[];
  patterns: ActivityPattern | null;
  recommendations: CollaborationRecommendation | null;
  loading: boolean;
  error: string | null;
}

export const useAdvancedAnalytics = () => {
  const [state, setState] = useState<AnalyticsState>({
    userEngagement: null,
    documentPopularity: null,
    teamSummary: null,
    forecast: null,
    anomalies: [],
    patterns: null,
    recommendations: null,
    loading: false,
    error: null,
  });

  // Get user engagement score
  const getUserEngagement = useCallback(async (
    userId: string,
    includeRank = true,
    includePercentile = true
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<EngagementScore>(
        `${API_BASE}/api/v1/analytics/advanced/engagement/user/${userId}`,
        {
          params: { include_rank: includeRank, include_percentile: includePercentile },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        userEngagement: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch user engagement';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get document popularity
  const getDocumentPopularity = useCallback(async (
    documentId: string,
    includeRank = true
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<DocumentPopularity>(
        `${API_BASE}/api/v1/analytics/advanced/engagement/document/${documentId}`,
        {
          params: { include_rank: includeRank },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        documentPopularity: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch document popularity';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get team engagement summary
  const getTeamEngagement = useCallback(async (
    teamId: string,
    topN = 5
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<TeamEngagementSummary>(
        `${API_BASE}/api/v1/analytics/advanced/engagement/team`,
        {
          params: { team_id: teamId, top_n: topN },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        teamSummary: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch team engagement';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get forecast
  const getForecast = useCallback(async (
    metric: 'documents' | 'comments' | 'activity' | 'engagement',
    days = 7,
    confidence = 0.95
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<ForecastData>(
        `${API_BASE}/api/v1/analytics/advanced/predictions/forecast`,
        {
          params: { metric, days, confidence },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        forecast: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch forecast';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get anomalies
  const getAnomalies = useCallback(async (
    metric?: string,
    days = 7,
    minSeverity: 'low' | 'medium' | 'high' = 'low'
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<{ anomalies: AnomalyData[] }>(
        `${API_BASE}/api/v1/analytics/advanced/predictions/anomalies`,
        {
          params: { metric, days, min_severity: minSeverity },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        anomalies: response.data.anomalies,
        loading: false 
      }));
      return response.data.anomalies;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch anomalies';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get activity patterns
  const getActivityPatterns = useCallback(async (
    patternType: 'hourly' | 'daily' | 'weekly' = 'hourly',
    days = 30
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<ActivityPattern>(
        `${API_BASE}/api/v1/analytics/advanced/patterns/activity`,
        {
          params: { pattern_type: patternType, days },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        patterns: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch patterns';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get collaboration recommendations
  const getRecommendations = useCallback(async (
    userId: string,
    topN = 5
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<CollaborationRecommendation>(
        `${API_BASE}/api/v1/analytics/advanced/recommendations/collaboration`,
        {
          params: { user_id: userId, top_n: topN },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ 
        ...prev, 
        recommendations: response.data,
        loading: false 
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to fetch recommendations';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Clear error
  const clearError = useCallback(() => {
    setState(prev => ({ ...prev, error: null }));
  }, []);

  return {
    ...state,
    getUserEngagement,
    getDocumentPopularity,
    getTeamEngagement,
    getForecast,
    getAnomalies,
    getActivityPatterns,
    getRecommendations,
    clearError,
  };
};
