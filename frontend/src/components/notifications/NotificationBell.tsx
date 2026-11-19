/**
 * NotificationBell Component - Phase 2B Week 5
 * Bell icon with badge + dropdown preview
 */
import React, { useState, useRef, useEffect } from 'react';
import { useNotifications } from '../../hooks/useNotifications';
import './NotificationBell.css';

interface NotificationBellProps {
  position?: 'header' | 'sidebar';
  maxPreview?: number;
  showCount?: boolean;
  playSound?: boolean;
}

export const NotificationBell: React.FC<NotificationBellProps> = ({
  position = 'header',
  maxPreview = 5,
  showCount = true,
  playSound = true
}) => {
  const {
    notifications,
    unreadCount,
    isConnected,
    markAsRead,
    markAllAsRead,
    trackClick
  } = useNotifications();
  
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  
  // ========================================================================
  // Handlers
  // ========================================================================
  
  const toggleDropdown = () => {
    setIsOpen(!isOpen);
  };
  
  const handleNotificationClick = async (notificationId: string, link?: string) => {
    // Mark as read and clicked
    await markAsRead(notificationId);
    await trackClick(notificationId);
    
    // Navigate if link provided
    if (link) {
      window.location.href = link;
    }
    
    // Close dropdown
    setIsOpen(false);
  };
  
  const handleMarkAllRead = async () => {
    await markAllAsRead();
  };
  
  const handleViewAll = () => {
    window.location.href = '/notifications';
    setIsOpen(false);
  };
  
  // ========================================================================
  // Click Outside
  // ========================================================================
  
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);
  
  // ========================================================================
  // Render Helpers
  // ========================================================================
  
  const getPriorityIcon = (priority: string) => {
    switch (priority) {
      case 'urgent':
        return '🚨';
      case 'high':
        return '⚠️';
      case 'normal':
        return '📬';
      case 'low':
        return '📭';
      default:
        return '📬';
    }
  };
  
  const getTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      mention: '#10b981',
      comment: '#3b82f6',
      document: '#8b5cf6',
      version: '#f59e0b',
      insight: '#ec4899',
      search: '#6366f1',
      team: '#14b8a6',
      system: '#6b7280',
      custom: '#6366f1'
    };
    return colors[type] || '#6b7280';
  };
  
  const formatTimeAgo = (dateString: string) => {
    const now = new Date();
    const date = new Date(dateString);
    const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);
    
    if (seconds < 60) return 'just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    return `${Math.floor(seconds / 86400)}d ago`;
  };
  
  // Get preview notifications
  const previewNotifications = notifications.slice(0, maxPreview);
  const hasMore = notifications.length > maxPreview;
  
  // ========================================================================
  // Render
  // ========================================================================
  
  return (
    <div className={`notification-bell notification-bell-${position}`} ref={dropdownRef}>
      {/* Bell Button */}
      <button
        className={`notification-bell-button ${isOpen ? 'active' : ''} ${unreadCount > 0 ? 'has-unread' : ''}`}
        onClick={toggleDropdown}
        aria-label={`Notifications (${unreadCount} unread)`}
      >
        {/* Bell Icon */}
        <svg
          className="notification-bell-icon"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
          />
        </svg>
        
        {/* Badge */}
        {showCount && unreadCount > 0 && (
          <span className="notification-bell-badge">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
        
        {/* Connection Status Indicator */}
        <span className={`notification-bell-status ${isConnected ? 'connected' : 'disconnected'}`} />
      </button>
      
      {/* Dropdown */}
      {isOpen && (
        <div className={`notification-bell-dropdown notification-bell-dropdown-${position}`}>
          {/* Header */}
          <div className="notification-bell-dropdown-header">
            <h3>Notifications</h3>
            {unreadCount > 0 && (
              <button
                className="notification-bell-mark-all"
                onClick={handleMarkAllRead}
              >
                Mark all read
              </button>
            )}
          </div>
          
          {/* Notifications List */}
          <div className="notification-bell-dropdown-content">
            {previewNotifications.length === 0 ? (
              <div className="notification-bell-empty">
                <svg
                  className="notification-bell-empty-icon"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"
                  />
                </svg>
                <p>No notifications yet</p>
                <span>You're all caught up!</span>
              </div>
            ) : (
              previewNotifications.map(notification => (
                <div
                  key={notification.id}
                  className={`notification-bell-item ${!notification.is_read ? 'unread' : ''}`}
                  onClick={() => handleNotificationClick(notification.id, notification.link)}
                >
                  {/* Left Border (Priority) */}
                  <div
                    className="notification-bell-item-border"
                    style={{ backgroundColor: getTypeColor(notification.type) }}
                  />
                  
                  {/* Icon */}
                  <div className="notification-bell-item-icon">
                    <span>{getPriorityIcon(notification.priority)}</span>
                  </div>
                  
                  {/* Content */}
                  <div className="notification-bell-item-content">
                    <div className="notification-bell-item-title">
                      {notification.title}
                      {!notification.is_read && (
                        <span className="notification-bell-item-unread-dot" />
                      )}
                    </div>
                    <div className="notification-bell-item-message">
                      {notification.message}
                    </div>
                    <div className="notification-bell-item-time">
                      {formatTimeAgo(notification.created_at)}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
          
          {/* Footer */}
          <div className="notification-bell-dropdown-footer">
            <button
              className="notification-bell-view-all"
              onClick={handleViewAll}
            >
              View all notifications
              {hasMore && ` (${notifications.length - maxPreview} more)`}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
