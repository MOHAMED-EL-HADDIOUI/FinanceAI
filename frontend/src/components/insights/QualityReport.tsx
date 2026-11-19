/**
 * QualityReport Component
 * 
 * Detailed quality metrics visualization:
 * - Overall quality score with breakdown
 * - Readability metrics
 * - Complexity analysis
 * - Comparison with workspace average
 * - Actionable recommendations
 */

import React from 'react';
import useInsights from '../../hooks/useInsights';
import './QualityReport.css';

interface QualityReportProps {
  documentId: string;
}

const QualityReport: React.FC<QualityReportProps> = ({ documentId }) => {
  const { insight, loading } = useInsights({ documentId });

  if (loading) {
    return <div className="quality-report__loading">Loading quality report...</div>;
  }

  if (!insight) {
    return <div className="quality-report__empty">No quality data available</div>;
  }

  const { quality, statistics } = insight;

  // Quality score color
  const getScoreColor = (score: number) => {
    if (score >= 80) return '#10B981';
    if (score >= 60) return '#3B82F6';
    if (score >= 40) return '#F59E0B';
    return '#EF4444';
  };

  // Get readability label
  const getReadabilityLabel = (grade: number) => {
    if (grade <= 6) return 'Very Easy';
    if (grade <= 8) return 'Easy';
    if (grade <= 10) return 'Moderate';
    if (grade <= 12) return 'Difficult';
    return 'Very Difficult';
  };

  return (
    <div className="quality-report">
      <div className="quality-report__header">
        <h3>Quality Report</h3>
        <div
          className="quality-report__overall-score"
          style={{ color: getScoreColor(quality.overall_score) }}
        >
          {Math.round(quality.overall_score)}/100
        </div>
      </div>

      {/* Quality Breakdown */}
      <div className="quality-report__section">
        <h4>Quality Breakdown</h4>
        <div className="quality-report__metrics">
          <div className="quality-report__metric">
            <div className="quality-report__metric-header">
              <span>Readability</span>
              <span className="quality-report__metric-value">
                Grade {Math.round(quality.readability_score)}
              </span>
            </div>
            <div className="quality-report__progress">
              <div
                className="quality-report__progress-fill"
                style={{
                  width: `${Math.min(100, (20 - quality.readability_score) * 5)}%`,
                  backgroundColor: '#3B82F6'
                }}
              ></div>
            </div>
            <p className="quality-report__metric-description">
              {getReadabilityLabel(quality.readability_score)} reading level
            </p>
          </div>

          <div className="quality-report__metric">
            <div className="quality-report__metric-header">
              <span>Completeness</span>
              <span className="quality-report__metric-value">
                {Math.round(quality.completeness_score)}%
              </span>
            </div>
            <div className="quality-report__progress">
              <div
                className="quality-report__progress-fill"
                style={{
                  width: `${quality.completeness_score}%`,
                  backgroundColor: '#8B5CF6'
                }}
              ></div>
            </div>
            <p className="quality-report__metric-description">
              Content coverage and thoroughness
            </p>
          </div>

          <div className="quality-report__metric">
            <div className="quality-report__metric-header">
              <span>Engagement</span>
              <span className="quality-report__metric-value">
                {Math.round(quality.engagement_score)}%
              </span>
            </div>
            <div className="quality-report__progress">
              <div
                className="quality-report__progress-fill"
                style={{
                  width: `${quality.engagement_score}%`,
                  backgroundColor: '#F59E0B'
                }}
              ></div>
            </div>
            <p className="quality-report__metric-description">
              Predicted reader engagement
            </p>
          </div>

          <div className="quality-report__metric">
            <div className="quality-report__metric-header">
              <span>SEO Score</span>
              <span className="quality-report__metric-value">
                {Math.round(quality.seo_score)}%
              </span>
            </div>
            <div className="quality-report__progress">
              <div
                className="quality-report__progress-fill"
                style={{
                  width: `${quality.seo_score}%`,
                  backgroundColor: '#EC4899'
                }}
              ></div>
            </div>
            <p className="quality-report__metric-description">
              Search engine optimization potential
            </p>
          </div>
        </div>
      </div>

      {/* Document Statistics */}
      <div className="quality-report__section">
        <h4>Document Statistics</h4>
        <div className="quality-report__stats-grid">
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Words</span>
            <span className="quality-report__stat-value">
              {statistics.word_count.toLocaleString()}
            </span>
          </div>
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Sentences</span>
            <span className="quality-report__stat-value">
              {statistics.sentence_count}
            </span>
          </div>
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Paragraphs</span>
            <span className="quality-report__stat-value">
              {statistics.paragraph_count}
            </span>
          </div>
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Avg Sentence Length</span>
            <span className="quality-report__stat-value">
              {Math.round(statistics.avg_sentence_length)} words
            </span>
          </div>
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Reading Time</span>
            <span className="quality-report__stat-value">
              {statistics.reading_time_minutes} min
            </span>
          </div>
          <div className="quality-report__stat">
            <span className="quality-report__stat-label">Vocabulary Richness</span>
            <span className="quality-report__stat-value">
              {Math.round(statistics.vocabulary_richness * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* Recommendations */}
      <div className="quality-report__section">
        <h4>Recommendations</h4>
        <div className="quality-report__recommendations">
          {quality.readability_score > 12 && (
            <div className="quality-report__recommendation">
              <span className="quality-report__recommendation-icon">📖</span>
              <div>
                <strong>Simplify Language</strong>
                <p>Reading level is high. Consider shorter sentences and simpler words.</p>
              </div>
            </div>
          )}
          {quality.completeness_score < 60 && (
            <div className="quality-report__recommendation">
              <span className="quality-report__recommendation-icon">📝</span>
              <div>
                <strong>Add More Detail</strong>
                <p>Document could be more complete. Add examples or explanations.</p>
              </div>
            </div>
          )}
          {quality.engagement_score < 50 && (
            <div className="quality-report__recommendation">
              <span className="quality-report__recommendation-icon">✨</span>
              <div>
                <strong>Improve Engagement</strong>
                <p>Use more engaging language, questions, or storytelling.</p>
              </div>
            </div>
          )}
          {quality.overall_score >= 80 && (
            <div className="quality-report__recommendation success">
              <span className="quality-report__recommendation-icon">🎉</span>
              <div>
                <strong>Excellent Quality!</strong>
                <p>Your document meets high quality standards.</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default QualityReport;
