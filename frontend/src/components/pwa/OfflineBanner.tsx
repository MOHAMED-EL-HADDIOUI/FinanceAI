import React, { useEffect, useState } from 'react';
import { usePWA } from '../../hooks/usePWA';
import './OfflineBanner.css';

interface OfflineBannerProps {
  /** Show retry button */
  showRetry?: boolean;
  /** Auto-hide when back online (ms delay) */
  autoHideDelay?: number;
  /** Custom offline message */
  offlineMessage?: string;
  /** Custom online message */
  onlineMessage?: string;
  /** Position */
  position?: 'top' | 'bottom';
  /** Callback when going offline */
  onOffline?: () => void;
  /** Callback when back online */
  onOnline?: () => void;
}

export function OfflineBanner({
  showRetry = true,
  autoHideDelay = 3000,
  offlineMessage = "You're offline. Some features may be limited.",
  onlineMessage = "You're back online!",
  position = 'top',
  onOffline,
  onOnline
}: OfflineBannerProps) {
  const { isOnline } = usePWA();
  const [showBanner, setShowBanner] = useState(!isOnline);
  const [showOnlineToast, setShowOnlineToast] = useState(false);
  const [wasOffline, setWasOffline] = useState(!isOnline);
  
  useEffect(() => {
    if (!isOnline) {
      // Going offline
      setShowBanner(true);
      setWasOffline(true);
      onOffline?.();
    } else if (wasOffline) {
      // Coming back online
      setShowBanner(false);
      setShowOnlineToast(true);
      onOnline?.();
      
      // Auto-hide online toast
      const timer = setTimeout(() => {
        setShowOnlineToast(false);
        setWasOffline(false);
      }, autoHideDelay);
      
      return () => clearTimeout(timer);
    }
  }, [isOnline, wasOffline, autoHideDelay, onOffline, onOnline]);
  
  const handleRetry = () => {
    window.location.reload();
  };
  
  if (!showBanner && !showOnlineToast) {
    return null;
  }
  
  return (
    <>
      {/* Offline banner */}
      {showBanner && (
        <div 
          className={`offline-banner offline-banner--${position} offline-banner--offline`}
          role="alert"
          aria-live="assertive"
        >
          <div className="offline-banner__content">
            <div className="offline-banner__icon offline-banner__icon--offline">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path 
                  d="M3.75 8.75a7.5 7.5 0 0111.5-6.33M16.25 11.25a7.5 7.5 0 01-11.5 6.33M18.75 10h-2.5M10 18.75v-2.5M3.75 10h-2.5M10 3.75v-2.5" 
                  stroke="currentColor" 
                  strokeWidth="2" 
                  strokeLinecap="round" 
                  strokeLinejoin="round"
                />
                <line x1="2" y1="2" x2="18" y2="18" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            
            <p className="offline-banner__message">
              {offlineMessage}
            </p>
            
            {showRetry && (
              <button
                type="button"
                className="offline-banner__button"
                onClick={handleRetry}
              >
                Retry
              </button>
            )}
          </div>
        </div>
      )}
      
      {/* Online toast */}
      {showOnlineToast && (
        <div 
          className={`offline-banner offline-banner--${position} offline-banner--online`}
          role="status"
          aria-live="polite"
        >
          <div className="offline-banner__content">
            <div className="offline-banner__icon offline-banner__icon--online">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path 
                  d="M16.25 6.25l-7.5 7.5-3.75-3.75" 
                  stroke="currentColor" 
                  strokeWidth="2" 
                  strokeLinecap="round" 
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            
            <p className="offline-banner__message">
              {onlineMessage}
            </p>
          </div>
        </div>
      )}
    </>
  );
}

// Inline offline indicator (for nav bar, etc.)
interface OfflineIndicatorProps {
  variant?: 'badge' | 'dot' | 'text';
  showWhenOnline?: boolean;
}

export function OfflineIndicator({ 
  variant = 'badge',
  showWhenOnline = false 
}: OfflineIndicatorProps) {
  const { isOnline } = usePWA();
  
  if (isOnline && !showWhenOnline) {
    return null;
  }
  
  if (variant === 'dot') {
    return (
      <span 
        className={`offline-indicator offline-indicator--dot ${isOnline ? 'offline-indicator--online' : ''}`}
        aria-label={isOnline ? 'Online' : 'Offline'}
      />
    );
  }
  
  if (variant === 'text') {
    return (
      <span 
        className={`offline-indicator offline-indicator--text ${isOnline ? 'offline-indicator--online' : ''}`}
      >
        {isOnline ? 'Online' : 'Offline'}
      </span>
    );
  }
  
  // Badge variant (default)
  return (
    <div 
      className={`offline-indicator offline-indicator--badge ${isOnline ? 'offline-indicator--online' : ''}`}
      role="status"
      aria-live="polite"
    >
      <span className="offline-indicator__dot" />
      <span className="offline-indicator__text">
        {isOnline ? 'Online' : 'Offline'}
      </span>
    </div>
  );
}

// Connection status component with details
interface ConnectionStatusProps {
  showDetails?: boolean;
}

export function ConnectionStatus({ showDetails = false }: ConnectionStatusProps) {
  const { isOnline } = usePWA();
  const [connectionType, setConnectionType] = useState<string>('unknown');
  const [effectiveType, setEffectiveType] = useState<string>('unknown');
  const [downlink, setDownlink] = useState<number | null>(null);
  const [rtt, setRtt] = useState<number | null>(null);
  
  useEffect(() => {
    if ('connection' in navigator) {
      const connection = (navigator as any).connection;
      
      const updateConnectionInfo = () => {
        setConnectionType(connection.type || 'unknown');
        setEffectiveType(connection.effectiveType || 'unknown');
        setDownlink(connection.downlink || null);
        setRtt(connection.rtt || null);
      };
      
      updateConnectionInfo();
      
      connection.addEventListener('change', updateConnectionInfo);
      
      return () => {
        connection.removeEventListener('change', updateConnectionInfo);
      };
    }
  }, []);
  
  return (
    <div className={`connection-status ${isOnline ? 'connection-status--online' : 'connection-status--offline'}`}>
      <div className="connection-status__header">
        <span className="connection-status__dot" />
        <span className="connection-status__label">
          {isOnline ? 'Online' : 'Offline'}
        </span>
      </div>
      
      {showDetails && isOnline && connectionType !== 'unknown' && (
        <div className="connection-status__details">
          <div className="connection-status__detail">
            <span className="connection-status__detail-label">Type:</span>
            <span className="connection-status__detail-value">{effectiveType}</span>
          </div>
          
          {downlink && (
            <div className="connection-status__detail">
              <span className="connection-status__detail-label">Speed:</span>
              <span className="connection-status__detail-value">{downlink} Mbps</span>
            </div>
          )}
          
          {rtt && (
            <div className="connection-status__detail">
              <span className="connection-status__detail-label">Latency:</span>
              <span className="connection-status__detail-value">{rtt} ms</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
