/**
 * InsightsDashboard Component
 * 
 * Main dashboard for AI-powered document insights:
 * - Summary display
 * - Sentiment visualization with gauge
 * - Quality score ring chart
 * - Topic tags cloud
 * - Statistics overview
 * - Quick actions
 */

import React, { useState, useEffect } from 'react';
import useInsights from '../../hooks/useInsights';
import './InsightsDashboard.css';

interface InsightsDashboardProps {
  documentId: string;
  content?: string;
  onRefresh?: () => void;
}

const InsightsDashboard: React.FC<InsightsDashboardProps> = ({
  documentId,
  content,
  onRefresh
}) => {
  const {
    insight,
    suggestions,
    loading,
    error,
    analyzeDocument,
    refreshInsights
  } = useInsights({ documentId, content });

  const [activeTab, setActiveTab] = useState<'summary' | 'quality' | 'topics'>('summary');

  // Analyze on mount if no insights exist
  useEffect(() => {
    if (!insight && content && !loading) {
      analyzeDocument(content);
    }
  }, [insight, content, loading, analyzeDocument]);

  const handleRefresh = async () => {
    if (content) {
      await refreshInsights(content);
      onRefresh?.();
    }
  };

  // Get sentiment color
  const getSentimentColor = (label: string) => {
    switch (label) {
      case 'positive':
        return '#10B981'; // green
      case 'negative':
        return '#EF4444'; // red
      default:
        return '#6B7280'; // gray
    }
  };

  // Get sentiment emoji
  const getSentimentEmoji = (label: string) => {
    switch (label) {
      case 'positive':
        return '😊';
      case 'negative':
        return '😞';
      default:
        return '😐';
    }
  };

  // Get quality color
  const getQualityColor = (score: number) => {
    if (score >= 80) return '#10B981'; // green
    if (score >= 60) return '#3B82F6'; // blue
    if (score >= 40) return '#F59E0B'; // yellow
    return '#EF4444'; // red
  };

  // Get quality label
  const getQualityLabel = (score: number) => {
    if (score >= 80) return 'Excellent';
    if (score >= 60) return 'Good';
    if (score >= 40) return 'Fair';
    return 'Poor';
  };

  // Loading state
  if (loading && !insight) {
    return (
      <div className="insights-dashboard">
        <div className="insights-dashboard__loading">
          <div className="insights-dashboard__spinner"></div>
          <p>Analyzing document with AI...</p>
        </div>
      </div>
    );
  }

  // Error state
  if (error && !insight) {
    return (
      <div className="insights-dashboard">
        <div className="insights-dashboard__error">
          <span className="insights-dashboard__error-icon">⚠️</span>
          <p>{error}</p>
          {content && (
            <button onClick={handleRefresh} className="insights-dashboard__retry-btn">
              Retry Analysis
            </button>
          )}
        </div>
      </div>
    );
  }

  // No insights state
  if (!insight) {
    return (
      <div className="insights-dashboard">
        <div className="insights-dashboard__empty">
          <span className="insights-dashboard__empty-icon">🤖</span>
          <h3>No Insights Yet</h3>
          <p>Analyze this document to unlock AI-powered insights</p>
          {content && (
            <button
              onClick={() => analyzeDocument(content)}
              className="insights-dashboard__analyze-btn"
            >
              Analyze Document
            </button>
          )}
        </div>
      </div>
    );
  }

  const { summary, sentiment, topics, quality, statistics } = insight;

  return (
    <div className="insights-dashboard">
      {/* Header */}
      <div className="insights-dashboard__header">
        <div className="insights-dashboard__title-group">
          <h2 className="insights-dashboard__title">Document Insights</h2>
          <p className="insights-dashboard__subtitle">
            AI-powered analysis • Last updated {new Date(insight.meta.analyzed_at).toLocaleDateString()}
          </p>
        </div>
        <button
          onClick={handleRefresh}
          className="insights-dashboard__refresh-btn"
          disabled={loading}
        >
          {loading ? '⏳' : '🔄'} Refresh
        </button>
      </div>

      {/* Key Metrics Cards */}
      <div className="insights-dashboard__metrics">
        {/* Summary Card */}
        <div className="insights-dashboard__metric-card">
          <div className="insights-dashboard__metric-icon">📝</div>
          <div className="insights-dashboard__metric-content">
            <div className="insights-dashboard__metric-label">Summary</div>
            <div className="insights-dashboard__metric-value">
              {summary.key_points?.length || 0} key points
            </div>
          </div>
        </div>

        {/* Sentiment Card */}
        <div className="insights-dashboard__metric-card">
          <div
            className="insights-dashboard__metric-icon"
            style={{ backgroundColor: getSentimentColor(sentiment.label) + '20' }}
          >
            {getSentimentEmoji(sentiment.label)}
          </div>
          <div className="insights-dashboard__metric-content">
            <div className="insights-dashboard__metric-label">Sentiment</div>
            <div
              className="insights-dashboard__metric-value"
              style={{ color: getSentimentColor(sentiment.label) }}
            >
              {sentiment.label}
            </div>
            <div className="insights-dashboard__metric-detail">
              {Math.round(sentiment.confidence * 100)}% confidence
            </div>
          </div>
        </div>

        {/* Quality Card */}
        <div className="insights-dashboard__metric-card">
          <div
            className="insights-dashboard__metric-icon"
            style={{ backgroundColor: getQualityColor(quality.overall_score) + '20' }}
          >
            ⭐
          </div>
          <div className="insights-dashboard__metric-content">
            <div className="insights-dashboard__metric-label">Quality</div>
            <div
              className="insights-dashboard__metric-value"
              style={{ color: getQualityColor(quality.overall_score) }}
            >
              {Math.round(quality.overall_score)}/100
            </div>
            <div className="insights-dashboard__metric-detail">
              {getQualityLabel(quality.overall_score)}
            </div>
          </div>
        </div>

        {/* Topics Card */}
        <div className="insights-dashboard__metric-card">
          <div className="insights-dashboard__metric-icon">🏷️</div>
          <div className="insights-dashboard__metric-content">
            <div className="insights-dashboard__metric-label">Topics</div>
            <div className="insights-dashboard__metric-value">
              {topics.topics?.length || 0} identified
            </div>
          </div>
        </div>
      </div>

      {/* Suggestions Banner */}
      {suggestions.length > 0 && (
        <div className="insights-dashboard__suggestions-banner">
          <div className="insights-dashboard__suggestions-icon">💡</div>
          <div className="insights-dashboard__suggestions-content">
            <strong>{suggestions.length} writing suggestions</strong>
            <span>Improve grammar, style, and readability</span>
          </div>
          <button className="insights-dashboard__suggestions-btn">
            View Suggestions →
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="insights-dashboard__tabs">
        <button
          className={`insights-dashboard__tab ${activeTab === 'summary' ? 'active' : ''}`}
          onClick={() => setActiveTab('summary')}
        >
          Summary
        </button>
        <button
          className={`insights-dashboard__tab ${activeTab === 'quality' ? 'active' : ''}`}
          onClick={() => setActiveTab('quality')}
        >
          Quality
        </button>
        <button
          className={`insights-dashboard__tab ${activeTab === 'topics' ? 'active' : ''}`}
          onClick={() => setActiveTab('topics')}
        >
          Topics
        </button>
      </div>

      {/* Tab Content */}
      <div className="insights-dashboard__content">
        {/* Summary Tab */}
        {activeTab === 'summary' && (
          <div className="insights-dashboard__summary">
            <div className="insights-dashboard__summary-text">
              <p>{summary.medium || summary.short}</p>
            </div>
            
            {summary.key_points && summary.key_points.length > 0 && (
              <div className="insights-dashboard__key-points">
                <h4>Key Points</h4>
                <ul>
                  {summary.key_points.map((point, idx) => (
                    <li key={idx}>{point}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="insights-dashboard__tone">
              <strong>Tone:</strong> {sentiment.tone}
            </div>
          </div>
        )}

        {/* Quality Tab */}
        {activeTab === 'quality' && (
          <div className="insights-dashboard__quality">
            <div className="insights-dashboard__quality-scores">
              <div className="insights-dashboard__quality-item">
                <div className="insights-dashboard__quality-bar">
                  <div className="insights-dashboard__quality-label">Overall Quality</div>
                  <div className="insights-dashboard__quality-value">
                    {Math.round(quality.overall_score)}%
                  </div>
                </div>
                <div className="insights-dashboard__progress-bar">
                  <div
                    className="insights-dashboard__progress-fill"
                    style={{
                      width: `${quality.overall_score}%`,
                      backgroundColor: getQualityColor(quality.overall_score)
                    }}
                  ></div>
                </div>
              </div>

              <div className="insights-dashboard__quality-item">
                <div className="insights-dashboard__quality-bar">
                  <div className="insights-dashboard__quality-label">Readability</div>
                  <div className="insights-dashboard__quality-value">
                    Grade {Math.round(quality.readability_score)}
                  </div>
                </div>
                <div className="insights-dashboard__progress-bar">
                  <div
                    className="insights-dashboard__progress-fill"
                    style={{
                      width: `${Math.min(100, quality.readability_score * 5)}%`,
                      backgroundColor: '#3B82F6'
                    }}
                  ></div>
                </div>
              </div>

              <div className="insights-dashboard__quality-item">
                <div className="insights-dashboard__quality-bar">
                  <div className="insights-dashboard__quality-label">Completeness</div>
                  <div className="insights-dashboard__quality-value">
                    {Math.round(quality.completeness_score)}%
                  </div>
                </div>
                <div className="insights-dashboard__progress-bar">
                  <div
                    className="insights-dashboard__progress-fill"
                    style={{
                      width: `${quality.completeness_score}%`,
                      backgroundColor: '#8B5CF6'
                    }}
                  ></div>
                </div>
              </div>

              <div className="insights-dashboard__quality-item">
                <div className="insights-dashboard__quality-bar">
                  <div className="insights-dashboard__quality-label">Engagement</div>
                  <div className="insights-dashboard__quality-value">
                    {Math.round(quality.engagement_score)}%
                  </div>
                </div>
                <div className="insights-dashboard__progress-bar">
                  <div
                    className="insights-dashboard__progress-fill"
                    style={{
                      width: `${quality.engagement_score}%`,
                      backgroundColor: '#F59E0B'
                    }}
                  ></div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Topics Tab */}
        {activeTab === 'topics' && (
          <div className="insights-dashboard__topics">
            {topics.topics && topics.topics.length > 0 && (
              <div className="insights-dashboard__topic-section">
                <h4>Topics</h4>
                <div className="insights-dashboard__topic-tags">
                  {topics.topics.map((topic, idx) => (
                    <span key={idx} className="insights-dashboard__topic-tag">
                      {topic}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {topics.categories && topics.categories.length > 0 && (
              <div className="insights-dashboard__topic-section">
                <h4>Categories</h4>
                <div className="insights-dashboard__topic-tags">
                  {topics.categories.map((cat, idx) => (
                    <span key={idx} className="insights-dashboard__topic-tag category">
                      {cat}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {topics.entities && (
              <div className="insights-dashboard__entities">
                {topics.entities.people && topics.entities.people.length > 0 && (
                  <div className="insights-dashboard__entity-group">
                    <h4>👤 People</h4>
                    <div className="insights-dashboard__entity-list">
                      {topics.entities.people.map((person, idx) => (
                        <span key={idx} className="insights-dashboard__entity">
                          {person}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {topics.entities.organizations && topics.entities.organizations.length > 0 && (
                  <div className="insights-dashboard__entity-group">
                    <h4>🏢 Organizations</h4>
                    <div className="insights-dashboard__entity-list">
                      {topics.entities.organizations.map((org, idx) => (
                        <span key={idx} className="insights-dashboard__entity">
                          {org}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {topics.entities.places && topics.entities.places.length > 0 && (
                  <div className="insights-dashboard__entity-group">
                    <h4>📍 Places</h4>
                    <div className="insights-dashboard__entity-list">
                      {topics.entities.places.map((place, idx) => (
                        <span key={idx} className="insights-dashboard__entity">
                          {place}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Statistics Footer */}
      <div className="insights-dashboard__stats">
        <div className="insights-dashboard__stat">
          <span className="insights-dashboard__stat-icon">📊</span>
          <span className="insights-dashboard__stat-value">
            {statistics.word_count.toLocaleString()}
          </span>
          <span className="insights-dashboard__stat-label">words</span>
        </div>
        <div className="insights-dashboard__stat">
          <span className="insights-dashboard__stat-icon">⏱️</span>
          <span className="insights-dashboard__stat-value">
            {statistics.reading_time_minutes}
          </span>
          <span className="insights-dashboard__stat-label">min read</span>
        </div>
        <div className="insights-dashboard__stat">
          <span className="insights-dashboard__stat-icon">📝</span>
          <span className="insights-dashboard__stat-value">
            {statistics.sentence_count}
          </span>
          <span className="insights-dashboard__stat-label">sentences</span>
        </div>
        <div className="insights-dashboard__stat">
          <span className="insights-dashboard__stat-icon">¶</span>
          <span className="insights-dashboard__stat-value">
            {statistics.paragraph_count}
          </span>
          <span className="insights-dashboard__stat-label">paragraphs</span>
        </div>
      </div>
    </div>
  );
};

export default InsightsDashboard;
