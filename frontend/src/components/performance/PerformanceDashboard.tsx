import React from 'react';
import { usePerformanceMonitor } from '../../hooks/usePerformanceMonitor';
import './PerformanceDashboard.css';

export function PerformanceDashboard() {
  const { metrics, ratings, overallScore, thresholds } = usePerformanceMonitor();
  
  const formatTime = (ms: number | null) => {
    if (ms === null) return 'N/A';
    return `${ms.toFixed(0)}ms`;
  };
  
  const formatCLS = (cls: number | null) => {
    if (cls === null) return 'N/A';
    return cls.toFixed(3);
  };
  
  const formatMemory = (percent: number | null) => {
    if (percent === null) return 'N/A';
    return `${percent.toFixed(1)}%`;
  };
  
  const getRatingColor = (rating: string) => {
    switch (rating) {
      case 'good': return '#10B981';
      case 'needs-improvement': return '#F59E0B';
      case 'poor': return '#EF4444';
      default: return '#94A3B8';
    }
  };
  
  const getScoreColor = (score: number) => {
    if (score >= 90) return '#10B981';
    if (score >= 50) return '#F59E0B';
    return '#EF4444';
  };
  
  return (
    <div className="perf-dashboard">
      <div className="perf-dashboard__header">
        <h2 className="perf-dashboard__title">Performance Metrics</h2>
        <div className="perf-dashboard__score" style={{ color: getScoreColor(overallScore) }}>
          <span className="perf-dashboard__score-value">{overallScore}</span>
          <span className="perf-dashboard__score-label">/100</span>
        </div>
      </div>
      
      <div className="perf-dashboard__grid">
        {/* Core Web Vitals */}
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">First Contentful Paint</h3>
            <span 
              className="perf-card__badge" 
              style={{ backgroundColor: getRatingColor(ratings.fcp) }}
            >
              {ratings.fcp}
            </span>
          </div>
          <div className="perf-card__value">{formatTime(metrics.fcp)}</div>
          <div className="perf-card__threshold">
            Good: ≤ {thresholds.fcp.good}ms
          </div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">Largest Contentful Paint</h3>
            <span 
              className="perf-card__badge" 
              style={{ backgroundColor: getRatingColor(ratings.lcp) }}
            >
              {ratings.lcp}
            </span>
          </div>
          <div className="perf-card__value">{formatTime(metrics.lcp)}</div>
          <div className="perf-card__threshold">
            Good: ≤ {thresholds.lcp.good}ms
          </div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">First Input Delay</h3>
            <span 
              className="perf-card__badge" 
              style={{ backgroundColor: getRatingColor(ratings.fid) }}
            >
              {ratings.fid}
            </span>
          </div>
          <div className="perf-card__value">{formatTime(metrics.fid)}</div>
          <div className="perf-card__threshold">
            Good: ≤ {thresholds.fid.good}ms
          </div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">Cumulative Layout Shift</h3>
            <span 
              className="perf-card__badge" 
              style={{ backgroundColor: getRatingColor(ratings.cls) }}
            >
              {ratings.cls}
            </span>
          </div>
          <div className="perf-card__value">{formatCLS(metrics.cls)}</div>
          <div className="perf-card__threshold">
            Good: ≤ {thresholds.cls.good}
          </div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">Time to First Byte</h3>
            <span 
              className="perf-card__badge" 
              style={{ backgroundColor: getRatingColor(ratings.ttfb) }}
            >
              {ratings.ttfb}
            </span>
          </div>
          <div className="perf-card__value">{formatTime(metrics.ttfb)}</div>
          <div className="perf-card__threshold">
            Good: ≤ {thresholds.ttfb.good}ms
          </div>
        </div>
        
        {/* Additional Metrics */}
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">DOM Content Loaded</h3>
          </div>
          <div className="perf-card__value">{formatTime(metrics.domContentLoaded)}</div>
          <div className="perf-card__threshold">Document ready</div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">Load Complete</h3>
          </div>
          <div className="perf-card__value">{formatTime(metrics.loadComplete)}</div>
          <div className="perf-card__threshold">All resources loaded</div>
        </div>
        
        <div className="perf-card">
          <div className="perf-card__header">
            <h3 className="perf-card__title">Memory Usage</h3>
          </div>
          <div className="perf-card__value">{formatMemory(metrics.memoryUsage)}</div>
          <div className="perf-card__threshold">JS heap usage</div>
        </div>
      </div>
      
      {/* Resource Counts */}
      <div className="perf-resources">
        <h3 className="perf-resources__title">Resource Counts</h3>
        <div className="perf-resources__grid">
          <div className="perf-resource">
            <span className="perf-resource__icon">📄</span>
            <span className="perf-resource__count">{metrics.jsCount}</span>
            <span className="perf-resource__label">JavaScript</span>
          </div>
          <div className="perf-resource">
            <span className="perf-resource__icon">🎨</span>
            <span className="perf-resource__count">{metrics.cssCount}</span>
            <span className="perf-resource__label">CSS</span>
          </div>
          <div className="perf-resource">
            <span className="perf-resource__icon">🖼️</span>
            <span className="perf-resource__count">{metrics.imageCount}</span>
            <span className="perf-resource__label">Images</span>
          </div>
          <div className="perf-resource">
            <span className="perf-resource__icon">🔤</span>
            <span className="perf-resource__count">{metrics.fontCount}</span>
            <span className="perf-resource__label">Fonts</span>
          </div>
        </div>
      </div>
    </div>
  );
}
