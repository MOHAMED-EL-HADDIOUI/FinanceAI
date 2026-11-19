/**
 * Insights Components - Barrel Export
 * Phase 2B Week 3: AI-Powered Document Insights
 */

export { default as InsightsDashboard } from './InsightsDashboard';
export { default as SuggestionsPanel } from './SuggestionsPanel';
export { default as QualityReport } from './QualityReport';
export { default as TopicExplorer } from './TopicExplorer';

// Re-export hook for convenience
export { useInsights } from '../../hooks/useInsights';

// Type exports for external use
export type {
  DocumentInsight,
  SentimentAnalysis,
  TopicTag,
  DocumentSuggestion,
  QualityMetrics,
  InsightStatistics,
  InsightsState,
  InsightsError
} from '../../hooks/useInsights';
