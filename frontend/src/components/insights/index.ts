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
  Sentiment as SentimentAnalysis,
  TopicTag,
  Suggestion as DocumentSuggestion,
  Quality as QualityMetrics,
  Statistics as InsightStatistics,
  Summary,
  Topics,
} from '../../hooks/useInsights';
