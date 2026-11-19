import React, { useEffect, useState } from 'react';
import { useAdvancedAnalytics } from '../../hooks/useAdvancedAnalytics';
import './EngagementDashboard.css';

interface EngagementDashboardProps {
  userId?: string;
  teamId?: string;
  documentId?: string;
  view?: 'user' | 'team' | 'document';
}

export const EngagementDashboard: React.FC<EngagementDashboardProps> = ({
  userId,
  teamId,
  documentId,
  view = 'user',
}) => {
  const {
    userEngagement,
    teamSummary,
    documentPopularity,
    loading,
    error,
    getUserEngagement,
    getTeamEngagement,
    getDocumentPopularity,
  } = useAdvancedAnalytics();

  const [selectedView, setSelectedView] = useState(view);

  useEffect(() => {
    if (selectedView === 'user' && userId) {
      getUserEngagement(userId, true, true);
    } else if (selectedView === 'team' && teamId) {
      getTeamEngagement(teamId, 5);
    } else if (selectedView === 'document' && documentId) {
      getDocumentPopularity(documentId, true);
    }
  }, [selectedView, userId, teamId, documentId]);

  const getScoreColor = (score: number): string => {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#3b82f6';
    if (score >= 40) return '#f59e0b';
    return '#ef4444';
  };

  const getTrendIcon = (direction: 'up' | 'down' | 'stable'): string => {
    if (direction === 'up') return '↗️';
    if (direction === 'down') return '↘️';
    return '→';
  };

  if (loading) {
    return (
      <div className="engagement-dashboard loading">
        <div className="spinner"></div>
        <p>Loading engagement data...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="engagement-dashboard error">
        <p>Error: {error}</p>
      </div>
    );
  }

  return (
    <div className="engagement-dashboard">
      <div className="dashboard-header">
        <h2>Engagement Dashboard</h2>
        <div className="view-selector">
          <button
            className={selectedView === 'user' ? 'active' : ''}
            onClick={() => setSelectedView('user')}
          >
            User
          </button>
          <button
            className={selectedView === 'team' ? 'active' : ''}
            onClick={() => setSelectedView('team')}
          >
            Team
          </button>
          <button
            className={selectedView === 'document' ? 'active' : ''}
            onClick={() => setSelectedView('document')}
          >
            Document
          </button>
        </div>
      </div>

      {selectedView === 'user' && userEngagement && (
        <div className="user-engagement-view">
          <div className="score-card primary">
            <div className="score-header">
              <h3>Engagement Score</h3>
              {userEngagement.rank && (
                <span className="rank">Rank #{userEngagement.rank}</span>
              )}
            </div>
            <div 
              className="score-value"
              style={{ color: getScoreColor(userEngagement.score) }}
            >
              {userEngagement.score.toFixed(1)}
            </div>
            {userEngagement.percentile && (
              <div className="percentile">
                Top {(100 - userEngagement.percentile).toFixed(0)}%
              </div>
            )}
            <div className="trend-indicator">
              <span>{getTrendIcon(userEngagement.trend.direction)}</span>
              <span className={`trend-${userEngagement.trend.direction}`}>
                {userEngagement.trend.change_7d >= 0 ? '+' : ''}
                {userEngagement.trend.change_7d.toFixed(1)} (7d)
              </span>
              <span className="trend-separator">|</span>
              <span className={`trend-${userEngagement.trend.direction}`}>
                {userEngagement.trend.change_30d >= 0 ? '+' : ''}
                {userEngagement.trend.change_30d.toFixed(1)} (30d)
              </span>
            </div>
          </div>

          <div className="breakdown-grid">
            <div className="breakdown-card">
              <div className="breakdown-icon">📄</div>
              <div className="breakdown-label">Documents Viewed</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.documents_viewed.toFixed(1)}
              </div>
              <div className="breakdown-weight">20% weight</div>
            </div>

            <div className="breakdown-card">
              <div className="breakdown-icon">💬</div>
              <div className="breakdown-label">Comments Made</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.comments_made.toFixed(1)}
              </div>
              <div className="breakdown-weight">25% weight</div>
            </div>

            <div className="breakdown-card">
              <div className="breakdown-icon">@</div>
              <div className="breakdown-label">Mentions Given</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.mentions_given.toFixed(1)}
              </div>
              <div className="breakdown-weight">15% weight</div>
            </div>

            <div className="breakdown-card">
              <div className="breakdown-icon">👍</div>
              <div className="breakdown-label">Reactions Given</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.reactions_given.toFixed(1)}
              </div>
              <div className="breakdown-weight">10% weight</div>
            </div>

            <div className="breakdown-card">
              <div className="breakdown-icon">✍️</div>
              <div className="breakdown-label">Documents Created</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.documents_created.toFixed(1)}
              </div>
              <div className="breakdown-weight">20% weight</div>
            </div>

            <div className="breakdown-card">
              <div className="breakdown-icon">🤝</div>
              <div className="breakdown-label">Collab Frequency</div>
              <div className="breakdown-value">
                {userEngagement.breakdown.collaboration_frequency.toFixed(1)}
              </div>
              <div className="breakdown-weight">10% weight</div>
            </div>
          </div>
        </div>
      )}

      {selectedView === 'team' && teamSummary && (
        <div className="team-engagement-view">
          <div className="team-overview">
            <div className="score-card">
              <h3>Team Average Score</h3>
              <div 
                className="score-value"
                style={{ color: getScoreColor(teamSummary.average_score) }}
              >
                {teamSummary.average_score.toFixed(1)}
              </div>
              <div className="team-stats">
                <span>{teamSummary.active_members} / {teamSummary.total_members} active</span>
              </div>
            </div>

            <div className="metrics-grid">
              <div className="metric-card">
                <div className="metric-label">Documents</div>
                <div className="metric-value">{teamSummary.metrics.total_documents}</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Comments</div>
                <div className="metric-value">{teamSummary.metrics.total_comments}</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Mentions</div>
                <div className="metric-value">{teamSummary.metrics.total_mentions}</div>
              </div>
              <div className="metric-card">
                <div className="metric-label">Reactions</div>
                <div className="metric-value">{teamSummary.metrics.total_reactions}</div>
              </div>
            </div>
          </div>

          <div className="top-contributors">
            <h3>Top Contributors</h3>
            <div className="contributors-list">
              {teamSummary.top_contributors.map((contributor, index) => (
                <div key={contributor.user_id} className="contributor-item">
                  <div className="contributor-rank">
                    {index === 0 ? '🥇' : index === 1 ? '🥈' : index === 2 ? '🥉' : `#${contributor.rank}`}
                  </div>
                  <div className="contributor-info">
                    <div className="contributor-id">{contributor.user_id}</div>
                    <div className="contributor-score">
                      Score: {contributor.score.toFixed(1)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="team-trends">
            <h3>7-Day Trends</h3>
            <div className="trend-cards">
              <div className="trend-card">
                <div className="trend-label">Engagement Change</div>
                <div className={`trend-value ${teamSummary.trends.engagement_change_7d >= 0 ? 'positive' : 'negative'}`}>
                  {teamSummary.trends.engagement_change_7d >= 0 ? '+' : ''}
                  {teamSummary.trends.engagement_change_7d.toFixed(1)}%
                </div>
              </div>
              <div className="trend-card">
                <div className="trend-label">Activity Change</div>
                <div className={`trend-value ${teamSummary.trends.activity_change_7d >= 0 ? 'positive' : 'negative'}`}>
                  {teamSummary.trends.activity_change_7d >= 0 ? '+' : ''}
                  {teamSummary.trends.activity_change_7d.toFixed(1)}%
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {selectedView === 'document' && documentPopularity && (
        <div className="document-engagement-view">
          <div className="score-card primary">
            <div className="score-header">
              <h3>Popularity Score</h3>
              {documentPopularity.rank && (
                <span className="rank">Rank #{documentPopularity.rank}</span>
              )}
            </div>
            <div 
              className="score-value"
              style={{ color: getScoreColor(documentPopularity.popularity_score) }}
            >
              {documentPopularity.popularity_score.toFixed(1)}
            </div>
            <div className="trend-badge trend-badge-{documentPopularity.trend}">
              {documentPopularity.trend}
            </div>
            <div className="engagement-rate">
              {(documentPopularity.engagement_rate * 100).toFixed(1)}% engagement rate
            </div>
          </div>

          <div className="document-metrics">
            <div className="metric-card">
              <div className="metric-icon">👁️</div>
              <div className="metric-label">Total Views</div>
              <div className="metric-value">{documentPopularity.metrics.total_views}</div>
            </div>
            <div className="metric-card">
              <div className="metric-icon">👥</div>
              <div className="metric-label">Unique Viewers</div>
              <div className="metric-value">{documentPopularity.metrics.unique_viewers}</div>
            </div>
            <div className="metric-card">
              <div className="metric-icon">💬</div>
              <div className="metric-label">Comments</div>
              <div className="metric-value">{documentPopularity.metrics.comments}</div>
            </div>
            <div className="metric-card">
              <div className="metric-icon">@</div>
              <div className="metric-label">Mentions</div>
              <div className="metric-value">{documentPopularity.metrics.mentions}</div>
            </div>
            <div className="metric-card">
              <div className="metric-icon">👍</div>
              <div className="metric-label">Reactions</div>
              <div className="metric-value">{documentPopularity.metrics.reactions}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
