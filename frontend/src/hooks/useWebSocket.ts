/**
 * WebSocket hook for real-time communication.
 * 
 * Features:
 * - Automatic connection management
 * - Reconnection with exponential backoff
 * - Room subscriptions
 * - Message sending/receiving
 * - Connection status tracking
 */

import { useEffect, useRef, useState, useCallback } from 'react';

export interface WebSocketMessage {
  type: string;
  [key: string]: any;
}

export interface WebSocketOptions {
  url: string;
  token?: string;
  reconnect?: boolean;
  reconnectDelay?: number;
  reconnectAttempts?: number;
  onMessage?: (message: WebSocketMessage) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Event) => void;
}

export interface UseWebSocketReturn {
  isConnected: boolean;
  connected: boolean;
  connectionStatus: 'connecting' | 'connected' | 'disconnected' | 'error';
  send: (message: WebSocketMessage) => void;
  subscribe: (eventType: string, handler: (data: any) => void) => () => void;
  lastMessage: WebSocketMessage | null;
  error: Event | null;
  reconnect: () => void;
}

export function useWebSocket(optionsOrUrl: string | WebSocketOptions): UseWebSocketReturn {
  const options: WebSocketOptions =
    typeof optionsOrUrl === 'string' ? { url: optionsOrUrl } : optionsOrUrl;
  const {
    url,
    token,
    reconnect = true,
    reconnectDelay = 1000,
    reconnectAttempts = 5,
    onMessage,
    onConnect,
    onDisconnect,
    onError,
  } = options;

  const [isConnected, setIsConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<'connecting' | 'connected' | 'disconnected' | 'error'>('disconnected');
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);
  const [error, setError] = useState<Event | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const listenersRef = useRef<Map<string, Set<(data: any) => void>>>(new Map());
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const intentionalCloseRef = useRef(false);

  const subscribe = useCallback((eventType: string, handler: (data: any) => void) => {
    if (!listenersRef.current.has(eventType)) {
      listenersRef.current.set(eventType, new Set());
    }
    listenersRef.current.get(eventType)!.add(handler);
    return () => {
      listenersRef.current.get(eventType)?.delete(handler);
    };
  }, []);

  /**
   * Build WebSocket URL with token if provided.
   */
  const buildUrl = useCallback(() => {
    const origin =
      typeof window !== 'undefined'
        ? window.location.origin.replace(/^http/, 'ws')
        : 'ws://localhost';
    const wsUrl = url.startsWith('ws://') || url.startsWith('wss://')
      ? new URL(url)
      : new URL(url, origin);
    if (token) {
      wsUrl.searchParams.set('token', token);
    }
    return wsUrl.toString();
  }, [url, token]);

  /**
   * Send message through WebSocket.
   */
  const send = useCallback((message: WebSocketMessage) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket is not connected. Message not sent:', message);
    }
  }, []);

  /**
   * Connect to WebSocket server.
   */
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return; // Already connected
    }

    setConnectionStatus('connecting');
    intentionalCloseRef.current = false;

    try {
      const ws = new WebSocket(buildUrl());
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        setConnectionStatus('connected');
        setError(null);
        reconnectAttemptsRef.current = 0;
        onConnect?.();
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as WebSocketMessage;
          setLastMessage(message);
          listenersRef.current.get(message.type)?.forEach((fn) => fn(message));
          onMessage?.(message);
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };

      ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        setError(event);
        setConnectionStatus('error');
        onError?.(event);
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        setIsConnected(false);
        setConnectionStatus('disconnected');
        wsRef.current = null;
        onDisconnect?.();

        // Attempt reconnection if not intentional close
        if (!intentionalCloseRef.current && reconnect && reconnectAttemptsRef.current < reconnectAttempts) {
          reconnectAttemptsRef.current += 1;
          const delay = reconnectDelay * Math.pow(2, reconnectAttemptsRef.current - 1);
          console.log(`Reconnecting in ${delay}ms (attempt ${reconnectAttemptsRef.current}/${reconnectAttempts})`);

          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, delay);
        }
      };
    } catch (error) {
      console.error('Failed to create WebSocket:', error);
      setConnectionStatus('error');
    }
  }, [buildUrl, reconnect, reconnectDelay, reconnectAttempts, onConnect, onMessage, onDisconnect, onError]);

  /**
   * Disconnect from WebSocket server.
   */
  const disconnect = useCallback(() => {
    intentionalCloseRef.current = true;
    
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setIsConnected(false);
    setConnectionStatus('disconnected');
  }, []);

  /**
   * Manually trigger reconnection.
   */
  const manualReconnect = useCallback(() => {
    disconnect();
    reconnectAttemptsRef.current = 0;
    setTimeout(() => {
      connect();
    }, 100);
  }, [connect, disconnect]);

  // Connect on mount, disconnect on unmount
  useEffect(() => {
    connect();

    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  // Ping/pong for keepalive
  useEffect(() => {
    if (!isConnected) return;

    const pingInterval = setInterval(() => {
      send({ type: 'ping', timestamp: new Date().toISOString() });
    }, 30000); // Ping every 30 seconds

    return () => clearInterval(pingInterval);
  }, [isConnected, send]);

  return {
    isConnected,
    connected: isConnected,
    connectionStatus,
    send,
    subscribe,
    lastMessage,
    error,
    reconnect: manualReconnect,
  };
}
