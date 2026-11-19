import React, { useEffect, useState } from 'react';
import { usePWA } from '../../hooks/usePWA';
import { useOfflineQueue } from '../../hooks/useOfflineQueue';
import { syncManager, SyncResult } from '../../lib/syncManager';
import './SyncStatus.css';

interface SyncStatusProps {
  /** Show detailed sync info */
  showDetails?: boolean;
  /** Auto-sync on mount */
  autoSync?: boolean;
  /** Sync interval in ms (0 = manual only) */
  syncInterval?: number;
}

export function SyncStatus({
  showDetails = false,
  autoSync = true,
  syncInterval = 0
}: SyncStatusProps) {
  const { isOnline } = usePWA();
  const { queueSize, isSyncing, pendingOperations, sync: syncQueue } = useOfflineQueue();
  const [lastSync, setLastSync] = useState<Date | null>(null);
  const [lastSyncResult, setLastSyncResult] = useState<SyncResult | null>(null);
  const [isSyncingAll, setIsSyncingAll] = useState(false);
  
  // Auto-sync on mount if online
  useEffect(() => {
    if (autoSync && isOnline && !syncManager.isSyncInProgress()) {
      handleSync();
    }
  }, [autoSync, isOnline]);
  
  // Periodic sync
  useEffect(() => {
    if (syncInterval > 0 && isOnline) {
      const interval = setInterval(() => {
        if (!syncManager.isSyncInProgress()) {
          handleSync();
        }
      }, syncInterval);
      
      return () => clearInterval(interval);
    }
  }, [syncInterval, isOnline]);
  
  // Listen for sync completion
  useEffect(() => {
    const unsubscribe = syncManager.onSync((result) => {
      setLastSync(new Date());
      setLastSyncResult(result);
      setIsSyncingAll(false);
    });
    
    return unsubscribe;
  }, []);
  
  const handleSync = async () => {
    if (!isOnline) {
      console.warn('[SyncStatus] Cannot sync while offline');
      return;
    }
    
    if (syncManager.isSyncInProgress()) {
      console.warn('[SyncStatus] Sync already in progress');
      return;
    }
    
    try {
      setIsSyncingAll(true);
      await syncManager.syncAll();
    } catch (error) {
      console.error('[SyncStatus] Sync failed:', error);
      setIsSyncingAll(false);
    }
  };
  
  const getSyncStatusIcon = () => {
    if (!isOnline) {
      return (
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className="sync-status__icon sync-status__icon--offline">
          <path 
            d="M3.75 8.75a7.5 7.5 0 0111.5-6.33M16.25 11.25a7.5 7.5 0 01-11.5 6.33" 
            stroke="currentColor" 
            strokeWidth="2" 
            strokeLinecap="round"
          />
          <line x1="2" y1="2" x2="18" y2="18" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
        </svg>
      );
    }
    
    if (isSyncingAll || isSyncing) {
      return (
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className="sync-status__icon sync-status__icon--syncing">
          <path 
            d="M4 10a6 6 0 1112 0" 
            stroke="currentColor" 
            strokeWidth="2" 
            strokeLinecap="round"
          />
          <path 
            d="M4 10l2-2m-2 2l-2-2" 
            stroke="currentColor" 
            strokeWidth="2" 
            strokeLinecap="round" 
            strokeLinejoin="round"
          />
        </svg>
      );
    }
    
    if (queueSize > 0) {
      return (
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className="sync-status__icon sync-status__icon--pending">
          <circle cx="10" cy="10" r="7" stroke="currentColor" strokeWidth="2"/>
          <path d="M10 6v4l3 2" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
        </svg>
      );
    }
    
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className="sync-status__icon sync-status__icon--synced">
        <circle cx="10" cy="10" r="7" stroke="currentColor" strokeWidth="2"/>
        <path 
          d="M7 10l2 2 4-4" 
          stroke="currentColor" 
          strokeWidth="2" 
          strokeLinecap="round" 
          strokeLinejoin="round"
        />
      </svg>
    );
  };
  
  const getSyncStatusText = () => {
    if (!isOnline) return 'Offline';
    if (isSyncingAll || isSyncing) return 'Syncing...';
    if (queueSize > 0) return `${queueSize} pending`;
    return 'All synced';
  };
  
  return (
    <div className={`sync-status ${!isOnline ? 'sync-status--offline' : ''}`}>
      <div className="sync-status__header">
        {getSyncStatusIcon()}
        <span className="sync-status__text">{getSyncStatusText()}</span>
        
        {isOnline && queueSize > 0 && !isSyncingAll && (
          <button
            type="button"
            className="sync-status__sync-button"
            onClick={handleSync}
            disabled={isSyncingAll}
          >
            Sync Now
          </button>
        )}
      </div>
      
      {showDetails && (
        <div className="sync-status__details">
          {lastSync && (
            <div className="sync-status__detail">
              <span className="sync-status__detail-label">Last sync:</span>
              <span className="sync-status__detail-value">
                {lastSync.toLocaleTimeString()}
              </span>
            </div>
          )}
          
          {lastSyncResult && (
            <>
              <div className="sync-status__detail">
                <span className="sync-status__detail-label">Synced:</span>
                <span className="sync-status__detail-value sync-status__detail-value--success">
                  {lastSyncResult.synced}
                </span>
              </div>
              
              {lastSyncResult.failed > 0 && (
                <div className="sync-status__detail">
                  <span className="sync-status__detail-label">Failed:</span>
                  <span className="sync-status__detail-value sync-status__detail-value--error">
                    {lastSyncResult.failed}
                  </span>
                </div>
              )}
              
              {lastSyncResult.conflicts > 0 && (
                <div className="sync-status__detail">
                  <span className="sync-status__detail-label">Conflicts:</span>
                  <span className="sync-status__detail-value sync-status__detail-value--warning">
                    {lastSyncResult.conflicts}
                  </span>
                </div>
              )}
            </>
          )}
          
          {queueSize > 0 && pendingOperations.length > 0 && (
            <div className="sync-status__queue">
              <div className="sync-status__queue-header">Pending Operations:</div>
              <ul className="sync-status__queue-list">
                {pendingOperations.slice(0, 3).map((op) => (
                  <li key={op.id} className="sync-status__queue-item">
                    <span className="sync-status__queue-operation">{op.operation}</span>
                    <span className="sync-status__queue-entity">{op.entityId.slice(0, 8)}</span>
                    {op.retries > 0 && (
                      <span className="sync-status__queue-retries">
                        ({op.retries} retries)
                      </span>
                    )}
                  </li>
                ))}
                {pendingOperations.length > 3 && (
                  <li className="sync-status__queue-more">
                    +{pendingOperations.length - 3} more
                  </li>
                )}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// Compact sync indicator for nav bar
interface SyncIndicatorProps {
  showLabel?: boolean;
}

export function SyncIndicator({ showLabel = false }: SyncIndicatorProps) {
  const { isOnline } = usePWA();
  const { queueSize, isSyncing } = useOfflineQueue();
  
  if (!isOnline) {
    return (
      <div className="sync-indicator sync-indicator--offline">
        <span className="sync-indicator__dot" />
        {showLabel && <span className="sync-indicator__label">Offline</span>}
      </div>
    );
  }
  
  if (isSyncing) {
    return (
      <div className="sync-indicator sync-indicator--syncing">
        <span className="sync-indicator__spinner" />
        {showLabel && <span className="sync-indicator__label">Syncing</span>}
      </div>
    );
  }
  
  if (queueSize > 0) {
    return (
      <div className="sync-indicator sync-indicator--pending">
        <span className="sync-indicator__badge">{queueSize}</span>
        {showLabel && <span className="sync-indicator__label">Pending</span>}
      </div>
    );
  }
  
  return (
    <div className="sync-indicator sync-indicator--synced">
      <span className="sync-indicator__dot" />
      {showLabel && <span className="sync-indicator__label">Synced</span>}
    </div>
  );
}
