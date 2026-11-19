/**
 * useNotifications Hook - Phase 2B Week 5
 * State management for real-time notifications
 */
import { useState, useEffect, useCallback, useRef } from 'react';
import useWebSocket, { ReadyState } from 'react-use-websocket';

// ============================================================================
// Types
// ============================================================================

export interface Notification {
  id: string;
  user_id: string;
  type: 'mention' | 'comment' | 'document' | 'version' | 'insight' | 'search' | 'team' | 'system' | 'custom';
  title: string;
  message: string;
  link?: string;
  metadata: Record<string, any>;
  priority: 'low' | 'normal' | 'high' | 'urgent';
  is_read: boolean;
  is_clicked: boolean;
  read_at?: string;
  clicked_at?: string;
  delivered_at: string;
  created_at: string;
  expires_at: string;
  age_minutes: number;
}

export interface NotificationPreference {
  id: string;
  user_id: string;
  type: string;
  channel: 'web' | 'email' | 'both' | 'none';
  enabled: boolean;
  quiet_hours_start?: string;
  quiet_hours_end?: string;
  digest_frequency: 'realtime' | 'hourly' | 'daily' | 'weekly';
  created_at: string;
  updated_at: string;
}

export interface NotificationRule {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  trigger: Record<string, any>;
  filters: Record<string, any>;
  actions: Record<string, any>;
  priority_override?: string;
  enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface NotificationFilters {
  unread_only?: boolean;
  type_filter?: string;
  priority_filter?: string;
  since?: string;
}

// ============================================================================
// Hook
// ============================================================================

export function useNotifications() {
  // State
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preferences, setPreferences] = useState<NotificationPreference | null>(null);
  const [rules, setRules] = useState<NotificationRule[]>([]);
  const [hasMore, setHasMore] = useState(true);
  
  // Pagination
  const [offset, setOffset] = useState(0);
  const limit = 20;
  
  // WebSocket
  const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/api/notifications/ws`;
  const token = localStorage.getItem('token') || '';
  
  const {
    sendJsonMessage,
    lastJsonMessage,
    readyState
  } = useWebSocket(`${wsUrl}?token=${token}`, {
    shouldReconnect: () => true,
    reconnectAttempts: 10,
    reconnectInterval: 3000,
    onOpen: () => console.log('WebSocket connected'),
    onClose: () => console.log('WebSocket disconnected'),
    onError: (event) => console.error('WebSocket error:', event)
  });
  
  const isConnected = readyState === ReadyState.OPEN;
  
  // Sound
  const audioRef = useRef<HTMLAudioElement | null>(null);
  
  // ========================================================================
  // API Calls
  // ========================================================================
  
  const fetchNotifications = useCallback(async (
    filters?: NotificationFilters,
    append: boolean = false
  ) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: (append ? offset : 0).toString()
      });
      
      if (filters?.unread_only) params.append('unread_only', 'true');
      if (filters?.type_filter) params.append('type_filter', filters.type_filter);
      if (filters?.priority_filter) params.append('priority_filter', filters.priority_filter);
      if (filters?.since) params.append('since', filters.since);
      
      const response = await fetch(`/api/notifications?${params}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to fetch notifications');
      
      const data = await response.json();
      
      if (append) {
        setNotifications(prev => [...prev, ...data.notifications]);
        setOffset(prev => prev + data.notifications.length);
      } else {
        setNotifications(data.notifications);
        setOffset(data.notifications.length);
      }
      
      setHasMore(data.has_more);
      
      // Update unread count
      fetchUnreadCount();
      
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch notifications');
    } finally {
      setIsLoading(false);
    }
  }, [token, offset, limit]);
  
  const fetchUnreadCount = useCallback(async () => {
    try {
      const response = await fetch('/api/notifications/unread', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to fetch unread count');
      
      const data = await response.json();
      setUnreadCount(data.unread_count);
      
    } catch (err) {
      console.error('Failed to fetch unread count:', err);
    }
  }, [token]);
  
  const markAsRead = useCallback(async (id: string) => {
    try {
      const response = await fetch(`/api/notifications/${id}/read`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to mark as read');
      
      const updated = await response.json();
      
      // Optimistic update
      setNotifications(prev =>
        prev.map(n => n.id === id ? { ...n, is_read: true, read_at: updated.read_at } : n)
      );
      
      setUnreadCount(prev => Math.max(0, prev - 1));
      
    } catch (err) {
      console.error('Failed to mark as read:', err);
    }
  }, [token]);
  
  const markAllAsRead = useCallback(async () => {
    try {
      const response = await fetch('/api/notifications/read-all', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to mark all as read');
      
      const data = await response.json();
      
      // Optimistic update
      setNotifications(prev =>
        prev.map(n => ({ ...n, is_read: true, read_at: new Date().toISOString() }))
      );
      
      setUnreadCount(0);
      
    } catch (err) {
      console.error('Failed to mark all as read:', err);
    }
  }, [token]);
  
  const trackClick = useCallback(async (id: string) => {
    try {
      await fetch(`/api/notifications/${id}/click`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      // Optimistic update
      setNotifications(prev =>
        prev.map(n => n.id === id
          ? { ...n, is_clicked: true, clicked_at: new Date().toISOString(), is_read: true }
          : n
        )
      );
      
    } catch (err) {
      console.error('Failed to track click:', err);
    }
  }, [token]);
  
  const deleteNotification = useCallback(async (id: string) => {
    try {
      const response = await fetch(`/api/notifications/${id}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to delete notification');
      
      // Remove from state
      setNotifications(prev => prev.filter(n => n.id !== id));
      
      // Update unread count if it was unread
      const notification = notifications.find(n => n.id === id);
      if (notification && !notification.is_read) {
        setUnreadCount(prev => Math.max(0, prev - 1));
      }
      
    } catch (err) {
      console.error('Failed to delete notification:', err);
    }
  }, [token, notifications]);
  
  // ========================================================================
  // Preferences
  // ========================================================================
  
  const fetchPreferences = useCallback(async () => {
    try {
      const response = await fetch('/api/notifications/preferences', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to fetch preferences');
      
      const data = await response.json();
      setPreferences(data.preferences[0] || null);
      
    } catch (err) {
      console.error('Failed to fetch preferences:', err);
    }
  }, [token]);
  
  const updatePreferences = useCallback(async (prefs: Partial<NotificationPreference>) => {
    try {
      const response = await fetch('/api/notifications/preferences', {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(prefs)
      });
      
      if (!response.ok) throw new Error('Failed to update preferences');
      
      const updated = await response.json();
      setPreferences(updated);
      
    } catch (err) {
      console.error('Failed to update preferences:', err);
    }
  }, [token]);
  
  // ========================================================================
  // Rules
  // ========================================================================
  
  const fetchRules = useCallback(async () => {
    try {
      const response = await fetch('/api/notifications/rules', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to fetch rules');
      
      const data = await response.json();
      setRules(data.rules);
      
    } catch (err) {
      console.error('Failed to fetch rules:', err);
    }
  }, [token]);
  
  const createRule = useCallback(async (ruleData: Partial<NotificationRule>) => {
    try {
      const response = await fetch('/api/notifications/rules', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(ruleData)
      });
      
      if (!response.ok) throw new Error('Failed to create rule');
      
      const newRule = await response.json();
      setRules(prev => [...prev, newRule]);
      
      return newRule;
      
    } catch (err) {
      console.error('Failed to create rule:', err);
      throw err;
    }
  }, [token]);
  
  const updateRule = useCallback(async (id: string, ruleData: Partial<NotificationRule>) => {
    try {
      const response = await fetch(`/api/notifications/rules/${id}`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(ruleData)
      });
      
      if (!response.ok) throw new Error('Failed to update rule');
      
      const updated = await response.json();
      setRules(prev => prev.map(r => r.id === id ? updated : r));
      
      return updated;
      
    } catch (err) {
      console.error('Failed to update rule:', err);
      throw err;
    }
  }, [token]);
  
  const deleteRule = useCallback(async (id: string) => {
    try {
      const response = await fetch(`/api/notifications/rules/${id}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      if (!response.ok) throw new Error('Failed to delete rule');
      
      setRules(prev => prev.filter(r => r.id !== id));
      
    } catch (err) {
      console.error('Failed to delete rule:', err);
      throw err;
    }
  }, [token]);
  
  // ========================================================================
  // Real-time
  // ========================================================================
  
  const connect = useCallback(() => {
    // WebSocket connects automatically via useWebSocket
  }, []);
  
  const disconnect = useCallback(() => {
    // WebSocket disconnects automatically
  }, []);
  
  // Handle incoming WebSocket messages
  useEffect(() => {
    if (!lastJsonMessage) return;
    
    const message = lastJsonMessage as any;
    
    if (message.type === 'notification') {
      const notification = message.data as Notification;
      
      // Add to notifications
      setNotifications(prev => [notification, ...prev]);
      
      // Update unread count
      if (!notification.is_read) {
        setUnreadCount(prev => prev + 1);
      }
      
      // Play sound if enabled
      playNotificationSound();
      
      // Show desktop notification if permitted
      showDesktopNotification(notification);
    }
    
  }, [lastJsonMessage]);
  
  // ========================================================================
  // Sound & Desktop Notifications
  // ========================================================================
  
  const playNotificationSound = useCallback(() => {
    if (!audioRef.current) {
      audioRef.current = new Audio('/sounds/notification.mp3');
    }
    
    audioRef.current.play().catch(err => {
      console.log('Audio play failed:', err);
    });
  }, []);
  
  const showDesktopNotification = useCallback((notification: Notification) => {
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification(notification.title, {
        body: notification.message,
        icon: '/logo192.png',
        tag: notification.id,
        requireInteraction: notification.priority === 'urgent'
      });
    }
  }, []);
  
  const requestNotificationPermission = useCallback(async () => {
    if ('Notification' in window && Notification.permission === 'default') {
      await Notification.requestPermission();
    }
  }, []);
  
  // ========================================================================
  // Pagination
  // ========================================================================
  
  const loadMore = useCallback(async () => {
    if (!hasMore || isLoading) return;
    await fetchNotifications(undefined, true);
  }, [hasMore, isLoading, fetchNotifications]);
  
  // ========================================================================
  // Initial Load
  // ========================================================================
  
  useEffect(() => {
    fetchNotifications();
    fetchUnreadCount();
    fetchPreferences();
    fetchRules();
    
    // Request notification permission on mount
    requestNotificationPermission();
  }, []);
  
  // ========================================================================
  // Return
  // ========================================================================
  
  return {
    // State
    notifications,
    unreadCount,
    isLoading,
    error,
    isConnected,
    preferences,
    rules,
    hasMore,
    
    // Actions
    fetchNotifications,
    markAsRead,
    markAllAsRead,
    trackClick,
    deleteNotification,
    
    // Preferences
    updatePreferences,
    
    // Rules
    createRule,
    updateRule,
    deleteRule,
    
    // Real-time
    connect,
    disconnect,
    
    // Pagination
    loadMore,
    
    // Permissions
    requestNotificationPermission
  };
}
