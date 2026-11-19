/**
 * NotificationCenter Component - Phase 2B Week 5
 * Full notification center with tabs, filtering, bulk actions
 */
import React, { useState, useEffect } from 'react';
import { useNotifications, Notification } from '../../hooks/useNotifications';
import './NotificationCenter.css';

type TabType = 'all' | 'unread' | 'mentions' | 'custom';

export const NotificationCenter: React.FC = () => {
  const {
    notifications,
    unreadCount,
    isLoading,
    isConnected,
    fetchNotifications,
    markAsRead,
    markAllAsRead,
    trackClick,
    deleteNotification,
    hasMore,
    loadMore
  } = useNotifications();
  
  // State
  const [activeTab, setActiveTab] = useState<TabType>('all');
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [showFilters, setShowFilters] = useState(false);
  const [typeFilter, setTypeFilter] = useState<string[]>([]);
  const [priorityFilter, setPriorityFilter] = useState<string[]>([]);
  
  // ========================================================================
  // Filters
  // ========================================================================
  
  const getFilteredNotifications = (): Notification[] => {
    let filtered = notifications;
    
    // Tab filter
    if (activeTab === 'unread') {
      filtered = filtered.filter(n => !n.is_read);
    } else if (activeTab === 'mentions') {
      filtered = filtered.filter(n => n.type === 'mention');
    } else if (activeTab === 'custom') {
      filtered = filtered.filter(n => n.type === 'custom');
    }
    
    // Type filter
    if (typeFilter.length > 0) {
      filtered = filtered.filter(n => typeFilter.includes(n.type));
    }
    
    // Priority filter
    if (priorityFilter.length > 0) {
      filtered = filtered.filter(n => priorityFilter.includes(n.priority));
    }
    
    return filtered;
  };
  
  const filteredNotifications = getFilteredNotifications();
  
  // ========================================================================
  // Time Grouping
  // ========================================================================
  
  const groupNotificationsByTime = (notifs: Notification[]) => {
    const groups: Record<string, Notification[]> = {
      today: [],
      yesterday: [],
      thisWeek: [],
      older: []
    };
    
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const thisWeek = new Date(today);
    thisWeek.setDate(thisWeek.getDate() - 7);
    
    notifs.forEach(notif => {
      const date = new Date(notif.created_at);
      
      if (date >= today) {
        groups.today.push(notif);
      } else if (date >= yesterday) {
        groups.yesterday.push(notif);
      } else if (date >= thisWeek) {
        groups.thisWeek.push(notif);
      } else {
        groups.older.push(notif);
      }
    });
    
    return groups;
  };
  
  const groupedNotifications = groupNotificationsByTime(filteredNotifications);
  
  // ========================================================================
  // Selection
  // ========================================================================
  
  const toggleSelection = (id: string) => {
    const newSelected = new Set(selectedIds);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedIds(newSelected);
  };
  
  const selectAll = () => {
    const allIds = new Set(filteredNotifications.map(n => n.id));
    setSelectedIds(allIds);
  };
  
  const deselectAll = () => {
    setSelectedIds(new Set());
  };
  
  const isAllSelected = selectedIds.size === filteredNotifications.length && filteredNotifications.length > 0;
  
  // ========================================================================
  // Bulk Actions
  // ========================================================================
  
  const bulkMarkAsRead = async () => {
    const promises = Array.from(selectedIds).map(id => markAsRead(id));
    await Promise.all(promises);
    setSelectedIds(new Set());
  };
  
  const bulkDelete = async () => {
    if (!window.confirm(`Delete ${selectedIds.size} notifications?`)) return;
    
    const promises = Array.from(selectedIds).map(id => deleteNotification(id));
    await Promise.all(promises);
    setSelectedIds(new Set());
  };
  
  // ========================================================================
  // Handlers
  // ========================================================================
  
  const handleNotificationClick = async (notification: Notification) => {
    await markAsRead(notification.id);
    
    if (notification.link) {
      await trackClick(notification.id);
      window.location.href = notification.link;
    }
  };
  
  const handleTabChange = (tab: TabType) => {
    setActiveTab(tab);
    setSelectedIds(new Set());
  };
  
  // ========================================================================
  // Render Helpers
  // ========================================================================
  
  const getTypeIcon = (type: string) => {
    const icons: Record<string, string> = {
      mention: '👤',
      comment: '💬',
      document: '📄',
      version: '🔄',
      insight: '💡',
      search: '🔍',
      team: '👥',
      system: '⚙️',
      custom: '⭐'
    };
    return icons[type] || '📬';
  };
  
  const getPriorityColor = (priority: string) => {
    const colors: Record<string, string> = {
      urgent: '#ef4444',
      high: '#f59e0b',
      normal: '#3b82f6',
      low: '#9ca3af'
    };
    return colors[priority] || '#9ca3af';
  };
  
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString();
  };
  
  // ========================================================================
  // Render
  // ========================================================================
  
  return (
    <div className="notification-center">
      {/* Header */}
      <div className="notification-center-header">
        <div className="notification-center-title">
          <h1>Notifications</h1>
          <span className="notification-center-status">
            {isConnected ? (
              <>
                <span className="status-dot connected" />
                Real-time
              </>
            ) : (
              <>
                <span className="status-dot disconnected" />
                Disconnected
              </>
            )}
          </span>
        </div>
        
        <div className="notification-center-actions">
          <button
            className="btn-secondary"
            onClick={() => setShowFilters(!showFilters)}
          >
            <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M3 3a1 1 0 011-1h12a1 1 0 011 1v3a1 1 0 01-.293.707L12 11.414V15a1 1 0 01-.293.707l-2 2A1 1 0 018 17v-5.586L3.293 6.707A1 1 0 013 6V3z" clipRule="evenodd" />
            </svg>
            Filters
          </button>
          
          {unreadCount > 0 && (
            <button
              className="btn-primary"
              onClick={markAllAsRead}
            >
              Mark all as read ({unreadCount})
            </button>
          )}
        </div>
      </div>
      
      {/* Tabs */}
      <div className="notification-center-tabs">
        <button
          className={`tab ${activeTab === 'all' ? 'active' : ''}`}
          onClick={() => handleTabChange('all')}
        >
          All
          <span className="tab-count">{notifications.length}</span>
        </button>
        
        <button
          className={`tab ${activeTab === 'unread' ? 'active' : ''}`}
          onClick={() => handleTabChange('unread')}
        >
          Unread
          {unreadCount > 0 && (
            <span className="tab-count badge">{unreadCount}</span>
          )}
        </button>
        
        <button
          className={`tab ${activeTab === 'mentions' ? 'active' : ''}`}
          onClick={() => handleTabChange('mentions')}
        >
          @Mentions
        </button>
        
        <button
          className={`tab ${activeTab === 'custom' ? 'active' : ''}`}
          onClick={() => handleTabChange('custom')}
        >
          Custom Rules
        </button>
      </div>
      
      {/* Filters (collapsible) */}
      {showFilters && (
        <div className="notification-center-filters">
          <div className="filter-section">
            <label>Type:</label>
            <div className="filter-chips">
              {['mention', 'comment', 'document', 'version', 'insight'].map(type => (
                <button
                  key={type}
                  className={`chip ${typeFilter.includes(type) ? 'active' : ''}`}
                  onClick={() => {
                    setTypeFilter(prev =>
                      prev.includes(type)
                        ? prev.filter(t => t !== type)
                        : [...prev, type]
                    );
                  }}
                >
                  {getTypeIcon(type)} {type}
                </button>
              ))}
            </div>
          </div>
          
          <div className="filter-section">
            <label>Priority:</label>
            <div className="filter-chips">
              {['urgent', 'high', 'normal', 'low'].map(priority => (
                <button
                  key={priority}
                  className={`chip ${priorityFilter.includes(priority) ? 'active' : ''}`}
                  onClick={() => {
                    setPriorityFilter(prev =>
                      prev.includes(priority)
                        ? prev.filter(p => p !== priority)
                        : [...prev, priority]
                    );
                  }}
                >
                  <span
                    className="priority-dot"
                    style={{ backgroundColor: getPriorityColor(priority) }}
                  />
                  {priority}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
      
      {/* Bulk Actions Bar */}
      {selectedIds.size > 0 && (
        <div className="notification-center-bulk-bar">
          <div className="bulk-info">
            <input
              type="checkbox"
              checked={isAllSelected}
              onChange={() => isAllSelected ? deselectAll() : selectAll()}
            />
            <span>{selectedIds.size} selected</span>
          </div>
          
          <div className="bulk-actions">
            <button onClick={bulkMarkAsRead}>
              <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
                <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
                <path fillRule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm9.707 5.707a1 1 0 00-1.414-1.414L9 12.586l-1.293-1.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
              Mark as read
            </button>
            
            <button onClick={bulkDelete} className="danger">
              <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              Delete
            </button>
            
            <button onClick={deselectAll}>
              Cancel
            </button>
          </div>
        </div>
      )}
      
      {/* Notifications List */}
      <div className="notification-center-content">
        {isLoading && notifications.length === 0 ? (
          <div className="notification-center-loading">
            <div className="spinner" />
            <p>Loading notifications...</p>
          </div>
        ) : filteredNotifications.length === 0 ? (
          <div className="notification-center-empty">
            <svg className="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
            </svg>
            <h3>No notifications</h3>
            <p>You're all caught up!</p>
          </div>
        ) : (
          <>
            {Object.entries(groupedNotifications).map(([group, notifs]) => (
              notifs.length > 0 && (
                <div key={group} className="notification-group">
                  <h3 className="group-title">
                    {group === 'today' ? 'Today' :
                     group === 'yesterday' ? 'Yesterday' :
                     group === 'thisWeek' ? 'This Week' :
                     'Older'}
                  </h3>
                  
                  {notifs.map(notification => (
                    <div
                      key={notification.id}
                      className={`notification-item ${!notification.is_read ? 'unread' : ''} ${selectedIds.has(notification.id) ? 'selected' : ''}`}
                    >
                      <input
                        type="checkbox"
                        className="notification-checkbox"
                        checked={selectedIds.has(notification.id)}
                        onChange={() => toggleSelection(notification.id)}
                        onClick={(e) => e.stopPropagation()}
                      />
                      
                      <div
                        className="notification-content"
                        onClick={() => handleNotificationClick(notification)}
                      >
                        <div className="notification-icon">
                          {getTypeIcon(notification.type)}
                        </div>
                        
                        <div className="notification-body">
                          <div className="notification-header">
                            <span className="notification-title">
                              {notification.title}
                            </span>
                            
                            <span
                              className="priority-badge"
                              style={{ backgroundColor: getPriorityColor(notification.priority) }}
                            >
                              {notification.priority}
                            </span>
                          </div>
                          
                          <p className="notification-message">
                            {notification.message}
                          </p>
                          
                          <div className="notification-footer">
                            <span className="notification-time">
                              {formatDate(notification.created_at)}
                            </span>
                            
                            {notification.link && (
                              <span className="notification-link">
                                <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
                                  <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                                  <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
                                </svg>
                                View
                              </span>
                            )}
                          </div>
                        </div>
                        
                        {!notification.is_read && (
                          <span className="unread-indicator" />
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )
            ))}
            
            {/* Load More */}
            {hasMore && (
              <div className="notification-center-load-more">
                <button
                  onClick={loadMore}
                  disabled={isLoading}
                  className="btn-secondary"
                >
                  {isLoading ? 'Loading...' : 'Load more'}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};
