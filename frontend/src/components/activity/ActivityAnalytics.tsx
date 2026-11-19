/**
 * Activity Analytics Component
 * 
 * Displays comprehensive activity analytics with charts and metrics.
 */

import React, { useState } from 'react';
import {
  useActivityAnalytics,
  useAnalyticsChartData
} from '../../hooks/useActivityAnalytics';

interface ActivityAnalyticsProps {
  organizationId: string;
  defaultDays?: number;
}

export const ActivityAnalytics: React.FC<ActivityAnalyticsProps> = ({
  organizationId,
  defaultDays = 30
}) => {
  const [dateRange, setDateRange] = useState({
    start: new Date(Date.now() - defaultDays * 24 * 60 * 60 * 1000),
    end: new Date()
  });
  const [groupBy, setGroupBy] = useState<'day' | 'week' | 'month'>('day');
  const [showExportMenu, setShowExportMenu] = useState(false);

  const {
    analytics,
    loading,
    error,
    loadAnalytics,
    exportFeed,
    exportAnalyticsReport
  } = useActivityAnalytics({
    organizationId,
    startDate: dateRange.start,
    endDate: dateRange.end,
    groupBy,
    autoLoad: true
  });

  const chartData = useAnalyticsChartData(analytics);

  const handleDateRangeChange = (days: number) => {
    const end = new Date();
    const start = new Date(Date.now() - days * 24 * 60 * 60 * 1000);
    setDateRange({ start, end });
    loadAnalytics(start, end, groupBy);
  };

  const handleExport = async (format: 'json' | 'csv') => {
    try {
      await exportFeed(format, {}, 1000);
      setShowExportMenu(false);
    } catch (err) {
      alert('Export failed');
    }
  };

  const handleExportReport = async () => {
    try {
      await exportAnalyticsReport(dateRange.start, dateRange.end);
      setShowExportMenu(false);
    } catch (err) {
      alert('Report export failed');
    }
  };

  if (loading && !analytics) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#6b7280' }}>
        Loading analytics...
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#ef4444' }}>
        Error: {error.message}
      </div>
    );
  }

  if (!analytics) {
    return null;
  }

  return (
    <div
      className="activity-analytics"
      style={{
        padding: '24px',
        backgroundColor: '#ffffff',
        border: '1px solid #e5e7eb',
        borderRadius: '8px'
      }}
    >
      {/* Header with Controls */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '24px'
        }}
      >
        <div>
          <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 600 }}>
            Activity Analytics
          </h2>
          <p style={{ margin: '4px 0 0 0', fontSize: '14px', color: '#6b7280' }}>
            {analytics.period.days} days · {analytics.summary.total_events.toLocaleString()} events
          </p>
        </div>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          {/* Time Range Selector */}
          <select
            value={defaultDays}
            onChange={(e) => handleDateRangeChange(Number(e.target.value))}
            style={{
              padding: '8px 12px',
              fontSize: '14px',
              border: '1px solid #d1d5db',
              borderRadius: '6px',
              backgroundColor: '#ffffff',
              cursor: 'pointer'
            }}
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
            <option value={365}>Last year</option>
          </select>

          {/* Group By Selector */}
          <select
            value={groupBy}
            onChange={(e) => {
              const newGroupBy = e.target.value as 'day' | 'week' | 'month';
              setGroupBy(newGroupBy);
              loadAnalytics(dateRange.start, dateRange.end, newGroupBy);
            }}
            style={{
              padding: '8px 12px',
              fontSize: '14px',
              border: '1px solid #d1d5db',
              borderRadius: '6px',
              backgroundColor: '#ffffff',
              cursor: 'pointer'
            }}
          >
            <option value="day">Daily</option>
            <option value="week">Weekly</option>
            <option value="month">Monthly</option>
          </select>

          {/* Export Menu */}
          <div style={{ position: 'relative' }}>
            <button
              onClick={() => setShowExportMenu(!showExportMenu)}
              style={{
                padding: '8px 16px',
                fontSize: '14px',
                borderRadius: '6px',
                border: '1px solid #d1d5db',
                backgroundColor: '#ffffff',
                color: '#374151',
                cursor: 'pointer'
              }}
            >
              📊 Export
            </button>

            {showExportMenu && (
              <div
                style={{
                  position: 'absolute',
                  right: 0,
                  top: '100%',
                  marginTop: '4px',
                  backgroundColor: '#ffffff',
                  border: '1px solid #e5e7eb',
                  borderRadius: '6px',
                  boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)',
                  zIndex: 10,
                  minWidth: '180px'
                }}
              >
                <button
                  onClick={() => handleExport('json')}
                  style={{
                    width: '100%',
                    padding: '10px 16px',
                    fontSize: '14px',
                    textAlign: 'left',
                    border: 'none',
                    backgroundColor: 'transparent',
                    cursor: 'pointer',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f3f4f6'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                  Export Feed (JSON)
                </button>
                <button
                  onClick={() => handleExport('csv')}
                  style={{
                    width: '100%',
                    padding: '10px 16px',
                    fontSize: '14px',
                    textAlign: 'left',
                    border: 'none',
                    backgroundColor: 'transparent',
                    cursor: 'pointer',
                    borderTop: '1px solid #e5e7eb',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f3f4f6'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                  Export Feed (CSV)
                </button>
                <button
                  onClick={handleExportReport}
                  style={{
                    width: '100%',
                    padding: '10px 16px',
                    fontSize: '14px',
                    textAlign: 'left',
                    border: 'none',
                    backgroundColor: 'transparent',
                    cursor: 'pointer',
                    borderTop: '1px solid #e5e7eb',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f3f4f6'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                  Full Analytics Report
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginBottom: '32px'
        }}
      >
        <div
          style={{
            padding: '20px',
            backgroundColor: '#f9fafb',
            borderRadius: '8px',
            border: '1px solid #e5e7eb'
          }}
        >
          <div style={{ fontSize: '13px', color: '#6b7280', marginBottom: '8px' }}>
            Total Events
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#111827' }}>
            {analytics.summary.total_events.toLocaleString()}
          </div>
        </div>

        <div
          style={{
            padding: '20px',
            backgroundColor: '#f9fafb',
            borderRadius: '8px',
            border: '1px solid #e5e7eb'
          }}
        >
          <div style={{ fontSize: '13px', color: '#6b7280', marginBottom: '8px' }}>
            Avg Per Day
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#111827' }}>
            {analytics.summary.avg_per_day.toFixed(1)}
          </div>
        </div>

        <div
          style={{
            padding: '20px',
            backgroundColor: '#f9fafb',
            borderRadius: '8px',
            border: '1px solid #e5e7eb'
          }}
        >
          <div style={{ fontSize: '13px', color: '#6b7280', marginBottom: '8px' }}>
            Active Users
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#111827' }}>
            {analytics.summary.unique_actors}
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px', marginBottom: '32px' }}>
        {/* Time Series Chart Placeholder */}
        <div
          style={{
            padding: '20px',
            backgroundColor: '#f9fafb',
            borderRadius: '8px',
            border: '1px solid #e5e7eb',
            minHeight: '300px'
          }}
        >
          <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', fontWeight: 600 }}>
            Activity Timeline
          </h3>
          <div style={{ color: '#6b7280', fontSize: '14px', textAlign: 'center', padding: '40px 0' }}>
            📈 Chart visualization would go here
            <br />
            <small>({analytics.time_series.length} data points)</small>
          </div>
        </div>

        {/* Top Contributors */}
        <div
          style={{
            padding: '20px',
            backgroundColor: '#f9fafb',
            borderRadius: '8px',
            border: '1px solid #e5e7eb'
          }}
        >
          <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', fontWeight: 600' }}>
            Top Contributors
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {analytics.top_contributors.slice(0, 5).map((contributor, idx) => (
              <div
                key={contributor.actor_id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '18px' }}>
                    {idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : '👤'}
                  </span>
                  <span style={{ fontSize: '14px', color: '#374151' }}>
                    {contributor.actor_id.split('@')[0]}
                  </span>
                </div>
                <span
                  style={{
                    fontSize: '14px',
                    fontWeight: 600,
                    color: '#6b7280'
                  }}
                >
                  {contributor.event_count}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Event Types Breakdown */}
      <div
        style={{
          padding: '20px',
          backgroundColor: '#f9fafb',
          borderRadius: '8px',
          border: '1px solid #e5e7eb'
        }}
      >
        <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', fontWeight: 600' }}>
          Event Types
        </h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '12px' }}>
          {analytics.event_types.slice(0, 8).map(eventType => (
            <div
              key={eventType.event_type}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                padding: '12px',
                backgroundColor: '#ffffff',
                borderRadius: '6px',
                border: '1px solid #e5e7eb'
              }}
            >
              <span style={{ fontSize: '13px', color: '#374151' }}>
                {eventType.event_type.split('.').pop()?.replace('_', ' ')}
              </span>
              <span style={{ fontSize: '13px', fontWeight: 600, color: '#6b7280' }}>
                {eventType.count}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
