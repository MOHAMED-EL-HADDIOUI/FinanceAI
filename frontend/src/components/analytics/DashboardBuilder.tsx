import React, { useState, useCallback } from 'react';
import { useDashboard } from '../../hooks/useDashboard';
import type { DashboardWidget, DashboardConfig } from '../../hooks/useDashboard';
import './DashboardBuilder.css';

interface DashboardBuilderProps {
  dashboardId?: string;
  onSave?: (dashboard: DashboardConfig) => void;
}

interface WidgetTemplate {
  type: DashboardWidget['widget_type'];
  title: string;
  icon: string;
  defaultConfig: DashboardWidget['config'];
  defaultSize: { w: number; h: number };
}

const WIDGET_TEMPLATES: WidgetTemplate[] = [
  {
    type: 'metric',
    title: 'Metric Card',
    icon: '📊',
    defaultConfig: { metric: 'engagement_score' },
    defaultSize: { w: 3, h: 2 },
  },
  {
    type: 'chart',
    title: 'Line Chart',
    icon: '📈',
    defaultConfig: { chart_type: 'line', data_source: 'activity' },
    defaultSize: { w: 6, h: 4 },
  },
  {
    type: 'chart',
    title: 'Bar Chart',
    icon: '📊',
    defaultConfig: { chart_type: 'bar', data_source: 'documents' },
    defaultSize: { w: 6, h: 4 },
  },
  {
    type: 'chart',
    title: 'Pie Chart',
    icon: '🥧',
    defaultConfig: { chart_type: 'pie', data_source: 'engagement' },
    defaultSize: { w: 4, h: 4 },
  },
  {
    type: 'table',
    title: 'Data Table',
    icon: '📋',
    defaultConfig: { data_source: 'recent_activity' },
    defaultSize: { w: 8, h: 4 },
  },
  {
    type: 'heatmap',
    title: 'Activity Heatmap',
    icon: '🔥',
    defaultConfig: { data_source: 'activity_pattern' },
    defaultSize: { w: 12, h: 6 },
  },
  {
    type: 'list',
    title: 'Top Contributors',
    icon: '👥',
    defaultConfig: { data_source: 'top_users', limit: 10 },
    defaultSize: { w: 4, h: 6 },
  },
];

export const DashboardBuilder: React.FC<DashboardBuilderProps> = ({
  dashboardId,
  onSave,
}) => {
  const {
    currentDashboard,
    widgets,
    loading,
    error,
    getDashboard,
    createDashboard,
    updateDashboard,
    addWidget,
    updateWidget,
    deleteWidget,
    updateWidgetPositions,
  } = useDashboard();

  const [editMode, setEditMode] = useState(false);
  const [dashboardName, setDashboardName] = useState('');
  const [dashboardLayout, setDashboardLayout] = useState<'grid' | 'masonry' | 'free'>('grid');
  const [selectedWidget, setSelectedWidget] = useState<DashboardWidget | null>(null);
  const [draggedWidget, setDraggedWidget] = useState<DashboardWidget | null>(null);
  const [showTemplates, setShowTemplates] = useState(false);

  // Load dashboard
  React.useEffect(() => {
    if (dashboardId) {
      getDashboard(dashboardId);
    }
  }, [dashboardId]);

  React.useEffect(() => {
    if (currentDashboard) {
      setDashboardName(currentDashboard.name);
      setDashboardLayout(currentDashboard.layout);
    }
  }, [currentDashboard]);

  // Create new dashboard
  const handleCreateDashboard = async () => {
    try {
      const newDashboard = await createDashboard({
        name: dashboardName || 'New Dashboard',
        layout: dashboardLayout,
        settings: { columns: 12, gap: 16 },
      });
      if (onSave) onSave(newDashboard);
    } catch (err) {
      console.error('Failed to create dashboard:', err);
    }
  };

  // Update dashboard
  const handleUpdateDashboard = async () => {
    if (!currentDashboard) return;
    try {
      const updated = await updateDashboard(currentDashboard.id, {
        name: dashboardName,
        layout: dashboardLayout,
      });
      if (onSave) onSave(updated);
      setEditMode(false);
    } catch (err) {
      console.error('Failed to update dashboard:', err);
    }
  };

  // Add widget from template
  const handleAddWidget = async (template: WidgetTemplate) => {
    if (!currentDashboard) return;

    // Find next available position
    const occupiedPositions = widgets.map(w => ({
      x: w.position.x,
      y: w.position.y,
      w: w.position.w,
      h: w.position.h,
    }));

    let position = { x: 0, y: 0, w: template.defaultSize.w, h: template.defaultSize.h };
    
    // Simple positioning: find first available row
    let maxY = 0;
    occupiedPositions.forEach(p => {
      if (p.y + p.h > maxY) maxY = p.y + p.h;
    });
    position.y = maxY;

    try {
      await addWidget(currentDashboard.id, {
        widget_type: template.type,
        title: template.title,
        config: template.defaultConfig,
        position,
      });
      setShowTemplates(false);
    } catch (err) {
      console.error('Failed to add widget:', err);
    }
  };

  // Delete widget
  const handleDeleteWidget = async (widgetId: string) => {
    if (!confirm('Delete this widget?')) return;
    try {
      await deleteWidget(widgetId);
    } catch (err) {
      console.error('Failed to delete widget:', err);
    }
  };

  // Widget drag handlers
  const handleDragStart = (e: React.DragEvent, widget: DashboardWidget) => {
    setDraggedWidget(widget);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = async (e: React.DragEvent, targetWidget: DashboardWidget) => {
    e.preventDefault();
    if (!draggedWidget || draggedWidget.id === targetWidget.id) return;

    // Swap positions
    const updates = [
      {
        widget_id: draggedWidget.id,
        position: targetWidget.position,
      },
      {
        widget_id: targetWidget.id,
        position: draggedWidget.position,
      },
    ];

    try {
      await updateWidgetPositions(updates);
      setDraggedWidget(null);
    } catch (err) {
      console.error('Failed to update positions:', err);
    }
  };

  // Update widget config
  const handleUpdateWidgetConfig = async (widgetId: string, config: any) => {
    try {
      await updateWidget(widgetId, { config });
      setSelectedWidget(null);
    } catch (err) {
      console.error('Failed to update widget:', err);
    }
  };

  // Resize widget
  const handleResizeWidget = async (widgetId: string, newSize: { w: number; h: number }) => {
    const widget = widgets.find(w => w.id === widgetId);
    if (!widget) return;

    try {
      await updateWidget(widgetId, {
        position: { ...widget.position, ...newSize },
      });
    } catch (err) {
      console.error('Failed to resize widget:', err);
    }
  };

  if (loading) {
    return (
      <div className="dashboard-builder loading">
        <div className="spinner"></div>
        <p>Loading dashboard builder...</p>
      </div>
    );
  }

  return (
    <div className="dashboard-builder">
      <div className="builder-header">
        <div className="header-left">
          {editMode ? (
            <input
              type="text"
              value={dashboardName}
              onChange={(e) => setDashboardName(e.target.value)}
              placeholder="Dashboard name"
              className="dashboard-name-input"
            />
          ) : (
            <h2>{currentDashboard?.name || 'New Dashboard'}</h2>
          )}
        </div>

        <div className="header-actions">
          {editMode ? (
            <>
              <button onClick={handleUpdateDashboard} className="btn-primary">
                Save
              </button>
              <button onClick={() => setEditMode(false)} className="btn-secondary">
                Cancel
              </button>
            </>
          ) : (
            <>
              <button onClick={() => setEditMode(true)} className="btn-secondary">
                ✏️ Edit
              </button>
              <button onClick={() => setShowTemplates(true)} className="btn-primary">
                + Add Widget
              </button>
            </>
          )}
        </div>
      </div>

      {editMode && (
        <div className="builder-controls">
          <div className="control-group">
            <label>Layout:</label>
            <select
              value={dashboardLayout}
              onChange={(e) => setDashboardLayout(e.target.value as any)}
            >
              <option value="grid">Grid</option>
              <option value="masonry">Masonry</option>
              <option value="free">Free</option>
            </select>
          </div>
        </div>
      )}

      {error && (
        <div className="builder-error">
          <p>{error}</p>
        </div>
      )}

      <div className={`dashboard-canvas layout-${dashboardLayout}`}>
        {widgets.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📊</div>
            <h3>No widgets yet</h3>
            <p>Click "Add Widget" to get started</p>
            <button onClick={() => setShowTemplates(true)} className="btn-primary">
              Add Your First Widget
            </button>
          </div>
        ) : (
          <div className="widgets-grid">
            {widgets.map((widget) => (
              <div
                key={widget.id}
                className={`dashboard-widget widget-${widget.widget_type}`}
                style={{
                  gridColumn: `span ${widget.position.w}`,
                  gridRow: `span ${widget.position.h}`,
                }}
                draggable={editMode}
                onDragStart={(e) => handleDragStart(e, widget)}
                onDragOver={handleDragOver}
                onDrop={(e) => handleDrop(e, widget)}
              >
                <div className="widget-header">
                  <h4>{widget.title}</h4>
                  {editMode && (
                    <div className="widget-actions">
                      <button
                        onClick={() => setSelectedWidget(widget)}
                        className="btn-icon"
                        title="Configure"
                      >
                        ⚙️
                      </button>
                      <button
                        onClick={() => handleDeleteWidget(widget.id)}
                        className="btn-icon"
                        title="Delete"
                      >
                        🗑️
                      </button>
                    </div>
                  )}
                </div>

                <div className="widget-content">
                  {widget.widget_type === 'metric' && (
                    <div className="metric-widget">
                      <div className="metric-value">--</div>
                      <div className="metric-label">{widget.config.metric}</div>
                    </div>
                  )}
                  {widget.widget_type === 'chart' && (
                    <div className="chart-widget">
                      <div className="chart-placeholder">
                        📈 {widget.config.chart_type} chart
                      </div>
                    </div>
                  )}
                  {widget.widget_type === 'table' && (
                    <div className="table-widget">
                      <div className="table-placeholder">
                        📋 Data table
                      </div>
                    </div>
                  )}
                  {widget.widget_type === 'heatmap' && (
                    <div className="heatmap-widget">
                      <div className="heatmap-placeholder">
                        🔥 Activity heatmap
                      </div>
                    </div>
                  )}
                  {widget.widget_type === 'list' && (
                    <div className="list-widget">
                      <div className="list-placeholder">
                        👥 List items
                      </div>
                    </div>
                  )}
                </div>

                {editMode && (
                  <div className="widget-resize-handles">
                    <button
                      className="resize-handle resize-w"
                      onClick={() => handleResizeWidget(widget.id, {
                        w: Math.max(2, widget.position.w - 1),
                        h: widget.position.h,
                      })}
                    >
                      ◀
                    </button>
                    <button
                      className="resize-handle resize-e"
                      onClick={() => handleResizeWidget(widget.id, {
                        w: Math.min(12, widget.position.w + 1),
                        h: widget.position.h,
                      })}
                    >
                      ▶
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Widget Templates Modal */}
      {showTemplates && (
        <div className="modal-overlay" onClick={() => setShowTemplates(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Add Widget</h3>
              <button onClick={() => setShowTemplates(false)} className="btn-close">
                ✕
              </button>
            </div>
            <div className="templates-grid">
              {WIDGET_TEMPLATES.map((template, index) => (
                <div
                  key={index}
                  className="template-card"
                  onClick={() => handleAddWidget(template)}
                >
                  <div className="template-icon">{template.icon}</div>
                  <div className="template-title">{template.title}</div>
                  <div className="template-size">
                    {template.defaultSize.w} × {template.defaultSize.h}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Widget Config Modal */}
      {selectedWidget && (
        <div className="modal-overlay" onClick={() => setSelectedWidget(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Configure Widget</h3>
              <button onClick={() => setSelectedWidget(null)} className="btn-close">
                ✕
              </button>
            </div>
            <div className="config-form">
              <div className="form-group">
                <label>Title:</label>
                <input
                  type="text"
                  value={selectedWidget.title}
                  onChange={(e) => setSelectedWidget({
                    ...selectedWidget,
                    title: e.target.value,
                  })}
                />
              </div>
              <div className="form-group">
                <label>Refresh Interval (seconds):</label>
                <input
                  type="number"
                  value={selectedWidget.config.refresh_interval || 60}
                  onChange={(e) => setSelectedWidget({
                    ...selectedWidget,
                    config: {
                      ...selectedWidget.config,
                      refresh_interval: Number(e.target.value),
                    },
                  })}
                />
              </div>
              <button
                onClick={() => handleUpdateWidgetConfig(selectedWidget.id, selectedWidget.config)}
                className="btn-primary"
              >
                Save Changes
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
