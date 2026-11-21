/**
 * Presence hook for tracking active users in a room.
 * 
 * Features:
 * - Track who's online in a document/room
 * - Cursor positions
 * - Selections
 * - User colors
 * - Idle detection
 */

import { useEffect, useState, useCallback, useRef } from 'react';
import { useWebSocket, WebSocketMessage } from './useWebSocket';

export interface CursorSelectionPoint {
  x: number;
  y: number;
}

export interface UserPresence {
  userId: string;
  connectionId: string;
  email?: string;
  status?: 'active' | 'idle' | 'away';
  cursor?: {
    x: number;
    y: number;
    line?: number;
    column?: number;
  };
  selection?: {
    start: number | CursorSelectionPoint;
    end: number | CursorSelectionPoint;
  };
  color: string;
  name?: string;
  lastUpdate: string;
  lastSeen?: number;
  currentPage?: number | string;
  isIdle: boolean;
}

export interface UsePresenceOptions {
  roomId: string;
  websocketUrl: string;
  token?: string;
  currentUserId: string;
  updateThrottle?: number; // ms between presence updates
  idleTimeout?: number; // ms before marking user as idle
}

const USER_COLORS = [
  '#FF6B6B', // Red
  '#4ECDC4', // Teal
  '#45B7D1', // Blue
  '#FFA07A', // Orange
  '#98D8C8', // Mint
  '#F7DC6F', // Yellow
  '#BB8FCE', // Purple
  '#85C1E2', // Sky blue
  '#F8B4D9', // Pink
  '#A8E6CF', // Green
];

export function usePresence(options: UsePresenceOptions) {
  const {
    roomId,
    websocketUrl,
    token,
    currentUserId,
    updateThrottle = 100,
    idleTimeout = 30000,
  } = options;

  const [presenceMap, setPresenceMap] = useState<Map<string, UserPresence>>(new Map());
  const [members, setMembers] = useState<string[]>([]);
  const lastUpdateRef = useRef<number>(0);
  const pendingUpdateRef = useRef<any>(null);
  const idleTimeoutsRef = useRef<Map<string, NodeJS.Timeout>>(new Map());

  /**
   * Assign a color to a user.
   */
  const getUserColor = useCallback((userId: string): string => {
    const hash = userId.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
    return USER_COLORS[hash % USER_COLORS.length];
  }, []);

  /**
   * Handle incoming WebSocket messages.
   */
  const handleMessage = useCallback((message: WebSocketMessage) => {
    switch (message.type) {
      case 'room.user_joined':
        setMembers((prev) => [...prev, message.user_id]);
        break;

      case 'room.user_left':
        setMembers((prev) => prev.filter((id) => id !== message.user_id));
        setPresenceMap((prev) => {
          const next = new Map(prev);
          // Remove all connections for this user
          Array.from(next.keys())
            .filter((connId) => next.get(connId)?.userId === message.user_id)
            .forEach((connId) => next.delete(connId));
          return next;
        });
        break;

      case 'presence.update':
        const { user_id, connection_id, presence } = message;
        setPresenceMap((prev) => {
          const next = new Map(prev);
          next.set(connection_id, {
            userId: user_id,
            connectionId: connection_id,
            cursor: presence.cursor,
            selection: presence.selection,
            color: getUserColor(user_id),
            name: presence.name,
            lastUpdate: message.timestamp,
            isIdle: false,
          });
          return next;
        });

        // Reset idle timeout for this connection
        if (idleTimeoutsRef.current.has(connection_id)) {
          clearTimeout(idleTimeoutsRef.current.get(connection_id)!);
        }
        idleTimeoutsRef.current.set(
          connection_id,
          setTimeout(() => {
            setPresenceMap((prev) => {
              const next = new Map(prev);
              const user = next.get(connection_id);
              if (user) {
                next.set(connection_id, { ...user, isIdle: true });
              }
              return next;
            });
          }, idleTimeout)
        );
        break;

      case 'document.sync':
        // Initial sync - set members list
        if (message.members) {
          setMembers(message.members);
        }
        break;
    }
  }, [getUserColor, idleTimeout]);

  const { isConnected, send } = useWebSocket({
    url: websocketUrl,
    token,
    onMessage: handleMessage,
  });

  /**
   * Update own presence (throttled).
   */
  const updatePresence = useCallback((presenceData: Partial<UserPresence>) => {
    const now = Date.now();
    
    // Throttle updates
    if (now - lastUpdateRef.current < updateThrottle) {
      // Queue update
      if (pendingUpdateRef.current) {
        clearTimeout(pendingUpdateRef.current);
      }
      pendingUpdateRef.current = setTimeout(() => {
        updatePresence(presenceData);
      }, updateThrottle);
      return;
    }

    lastUpdateRef.current = now;

    if (isConnected) {
      send({
        type: 'presence.update',
        presence: presenceData,
        timestamp: new Date().toISOString(),
      });
    }
  }, [isConnected, send, updateThrottle]);

  /**
   * Update cursor position.
   */
  const updateCursor = useCallback((cursor: UserPresence['cursor']) => {
    updatePresence({ cursor });
  }, [updatePresence]);

  /**
   * Update selection.
   */
  const updateSelection = useCallback((selection: UserPresence['selection']) => {
    updatePresence({ selection });
  }, [updatePresence]);

  /**
   * Get all present users (excluding self).
   */
  const getOtherUsers = useCallback((): UserPresence[] => {
    return Array.from(presenceMap.values()).filter(
      (user) => user.userId !== currentUserId
    );
  }, [presenceMap, currentUserId]);

  /**
   * Get presence for a specific user.
   */
  const getUserPresence = useCallback((userId: string): UserPresence | undefined => {
    return Array.from(presenceMap.values()).find(
      (user) => user.userId === userId
    );
  }, [presenceMap]);

  /**
   * Get count of online users (including self).
   */
  const getOnlineCount = useCallback((): number => {
    return new Set(members).size;
  }, [members]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pendingUpdateRef.current) {
        clearTimeout(pendingUpdateRef.current);
      }
      idleTimeoutsRef.current.forEach((timeout) => clearTimeout(timeout));
    };
  }, []);

  return {
    isConnected,
    presenceMap,
    members,
    updateCursor,
    updateSelection,
    updatePresence,
    getOtherUsers,
    getUserPresence,
    getOnlineCount,
  };
}
