import React, { useEffect, useState } from 'react';
import { useAdvancedAnalytics } from '../../hooks/useAdvancedAnalytics';
import './PredictiveAnalytics.css';

interface PredictiveAnalyticsProps {
  metric?: 'documents' | 'comments' | 'activity' | 'engagement';
  days?: number;
  showAnomalies?: boolean;
  showPatterns?: boolean;
}

export const PredictiveAnalytics: React.FC<PredictiveAnalyticsProps> = ({
  metric = 'activity',
  days = 7,
  showAnomalies = true,
  showPatterns = true,
}) => {
  const {
    forecast,
    anomalies,
    patterns,
    loading,
    error,
    getForecast,
    getAnomalies,
    getActivityPatterns,
  } = useAdvancedAnalytics();

  const [selectedMetric, setSelectedMetric] = useState(metric);
  const [forecastDays, setForecastDays] = useState(days);

  useEffect(() => {
    getForecast(selectedMetric, forecastDays, 0.95);
    if (showAnomalies) {
      getAnomalies(selectedMetric, 7, 'low');
    }
    if (showPatterns) {
      getActivityPatterns('hourly', 30);
    }
  }, [selectedMetric, forecastDays]);

  const getSeverityColor = (severity: 'low' | 'medium' | 'high'): string => {
    if (severity === 'high') return '#ef4444';
    if (severity === 'medium') return '#f59e0b';
    return '#3b82f6';
  };

  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  if (loading) {
    return (
      <div className="predictive-analytics loading">
        <div className="spinner"></div>
        <p>Loading predictive analytics...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="predictive-analytics error">
        <p>Error: {error}</p>
      </div>
    );
  }

  return (
    <div className="predictive-analytics">
      <div className="analytics-header">
        <h2>Predictive Analytics</h2>
        <div className="controls">
          <select
            value={selectedMetric}
            onChange={(e) => setSelectedMetric(e.target.value as any)}
            className="metric-selector"
          >
            <option value="documents">Documents</option>
            <option value="comments">Comments</option>
            <option value="activity">Activity</option>
            <option value="engagement">Engagement</option>
          </select>
          <select
            value={forecastDays}
            onChange={(e) => setForecastDays(Number(e.target.value))}
            className="days-selector"
          >
            <option value="3">3 days</option>
            <option value="7">7 days</option>
            <option value="14">14 days</option>
            <option value="30">30 days</option>
          </select>
        </div>
      </div>

      {forecast && (
        <div className="forecast-section">
          <div className="forecast-header">
            <h3>Forecast: {forecast.metric}</h3>
            <div className="model-info">
              <span>Method: {forecast.model_info.method}</span>
              <span>Accuracy: {(forecast.model_info.accuracy * 100).toFixed(1)}%</span>
              <span>RMSE: {forecast.model_info.rmse.toFixed(2)}</span>
            </div>
          </div>

          <div className="forecast-chart">
            <div className="chart-legend">
              <div className="legend-item">
                <span className="legend-color historical"></span>
                <span>Historical</span>
              </div>
              <div className="legend-item">
                <span className="legend-color predicted"></span>
                <span>Predicted</span>
              </div>
              <div className="legend-item">
                <span className="legend-color confidence"></span>
                <span>95% Confidence</span>
              </div>
            </div>

            <div className="chart-data">
              {forecast.historical.slice(-7).map((point, index) => (
                <div key={`hist-${index}`} className="data-point historical">
                  <div className="point-date">{formatDate(point.date)}</div>
                  <div className="point-value">{point.actual_value.toFixed(1)}</div>
                </div>
              ))}
              {forecast.predictions.map((point, index) => (
                <div key={`pred-${index}`} className="data-point predicted">
                  <div className="point-date">{formatDate(point.date)}</div>
                  <div className="point-value">{point.predicted_value.toFixed(1)}</div>
                  <div className="confidence-range">
                    [{point.confidence_lower.toFixed(1)} - {point.confidence_upper.toFixed(1)}]
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="forecast-summary">
            <div className="summary-card">
              <div className="summary-label">Next 7 Days Average</div>
              <div className="summary-value">
                {(forecast.predictions.slice(0, 7).reduce((sum, p) => sum + p.predicted_value, 0) / 7).toFixed(1)}
              </div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Peak Day</div>
              <div className="summary-value">
                {formatDate(
                  forecast.predictions.reduce((max, p) => 
                    p.predicted_value > max.predicted_value ? p : max
                  ).date
                )}
              </div>
            </div>
            <div className="summary-card">
              <div className="summary-label">Confidence Level</div>
              <div className="summary-value">
                {(forecast.predictions[0]?.confidence_level * 100).toFixed(0)}%
              </div>
            </div>
          </div>
        </div>
      )}

      {showAnomalies && anomalies.length > 0 && (
        <div className="anomalies-section">
          <h3>Detected Anomalies</h3>
          <div className="anomalies-list">
            {anomalies.map((anomaly, index) => (
              <div 
                key={index} 
                className="anomaly-card"
                style={{ borderLeftColor: getSeverityColor(anomaly.severity) }}
              >
                <div className="anomaly-header">
                  <span className={`severity-badge severity-${anomaly.severity}`}>
                    {anomaly.severity.toUpperCase()}
                  </span>
                  <span className="anomaly-time">
                    {new Date(anomaly.timestamp).toLocaleString()}
                  </span>
                </div>
                <div className="anomaly-metric">{anomaly.metric}</div>
                <div className="anomaly-description">{anomaly.description}</div>
                <div className="anomaly-values">
                  <div className="value-item">
                    <span className="value-label">Actual:</span>
                    <span className="value-number">{anomaly.value.toFixed(1)}</span>
                  </div>
                  <div className="value-item">
                    <span className="value-label">Expected:</span>
                    <span className="value-number">{anomaly.expected_value.toFixed(1)}</span>
                  </div>
                  <div className="value-item">
                    <span className="value-label">Deviation:</span>
                    <span className="value-number deviation">
                      {anomaly.deviation > 0 ? '+' : ''}{anomaly.deviation.toFixed(1)}σ
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {showPatterns && patterns && (
        <div className="patterns-section">
          <h3>Activity Patterns ({patterns.pattern_type})</h3>
          
          <div className="pattern-distribution">
            {patterns.distribution.map((item, index) => {
              const maxCount = Math.max(...patterns.distribution.map(d => d.count));
              const barHeight = (item.count / maxCount) * 100;
              
              return (
                <div key={index} className="distribution-bar">
                  <div 
                    className="bar"
                    style={{ height: `${barHeight}%` }}
                    title={`${item.period}: ${item.count} (${item.percentage.toFixed(1)}%)`}
                  >
                    <span className="bar-value">{item.count}</span>
                  </div>
                  <div className="bar-label">{item.period}</div>
                </div>
              );
            })}
          </div>

          <div className="pattern-insights">
            <h4>Peak Periods</h4>
            <div className="peak-periods">
              {patterns.peak_periods.map((period, index) => (
                <span key={index} className="peak-badge">
                  🔥 {period}
                </span>
              ))}
            </div>

            <h4>Insights</h4>
            <ul className="insights-list">
              {patterns.insights.map((insight, index) => (
                <li key={index} className="insight-item">
                  💡 {insight}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};
