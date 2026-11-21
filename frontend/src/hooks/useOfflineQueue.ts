import { useState, useEffect, useCallback, useRef } from 'react';
import { usePWA } from './usePWA';
import {
  queueSyncOperation,
  getSyncQueue,
  removeSyncQueueItem,
  clearSyncQueue,
  SyncQueueItem,
  StoreName
} from '../lib/indexedDB';

interface QueueOperation {
  id: string;
  operation: 'create' | 'update' | 'delete';
  storeName: StoreName;
  entityId: string;
  data: any;
  url: string;
  method: string;
  headers?: Record<string, string>;
}

interface UseOfflineQueueReturn {
  queueSize: number;
  isSyncing: boolean;
  pendingOperations: SyncQueueItem[];
  enqueue: (operation: Omit<QueueOperation, 'id'>) => Promise<void>;
  sync: () => Promise<void>;
  clearQueue: () => Promise<void>;
  retry: (id: string) => Promise<void>;
}

const MAX_RETRIES = 3;
const RETRY_DELAY = 1000; // 1 second

export function useOfflineQueue(): UseOfflineQueueReturn {
  const { isOnline } = usePWA();
  const [queueSize, setQueueSize] = useState(0);
  const [isSyncing, setIsSyncing] = useState(false);
  const [pendingOperations, setPendingOperations] = useState<SyncQueueItem[]>([]);
  const syncingRef = useRef(false);
  const autoSyncRef = useRef(true);
  
  // Load queue on mount
  useEffect(() => {
    loadQueue();
  }, []);
  
  // Auto-sync when coming online
  useEffect(() => {
    if (isOnline && autoSyncRef.current && queueSize > 0 && !syncingRef.current) {
      console.log('[OfflineQueue] Coming online, auto-syncing...');
      sync();
    }
  }, [isOnline, queueSize]);
  
  // Load queue from IndexedDB
  const loadQueue = useCallback(async () => {
    try {
      const queue = await getSyncQueue();
      setPendingOperations(queue);
      setQueueSize(queue.length);
    } catch (error) {
      console.error('[OfflineQueue] Failed to load queue:', error);
    }
  }, []);
  
  // Enqueue operation
  const enqueue = useCallback(async (operation: Omit<QueueOperation, 'id'>) => {
    const item: SyncQueueItem = {
      id: typeof crypto !== 'undefined' && crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`,
      operation: operation.operation,
      storeName: operation.storeName,
      entityId: operation.entityId,
      data: operation.data,
      url: operation.url,
      method: operation.method,
      headers: operation.headers || {},
      timestamp: Date.now(),
      retries: 0
    };
    
    try {
      await queueSyncOperation(item);
      await loadQueue();
      console.log('[OfflineQueue] Operation queued:', item.id);
      
      // Try to sync immediately if online
      if (isOnline && !syncingRef.current) {
        sync();
      }
    } catch (error) {
      console.error('[OfflineQueue] Failed to enqueue:', error);
      throw error;
    }
  }, [isOnline, loadQueue]);
  
  // Sync queue
  const sync = useCallback(async () => {
    if (!isOnline) {
      console.warn('[OfflineQueue] Cannot sync while offline');
      return;
    }
    
    if (syncingRef.current) {
      console.warn('[OfflineQueue] Sync already in progress');
      return;
    }
    
    syncingRef.current = true;
    setIsSyncing(true);
    
    try {
      const queue = await getSyncQueue();
      
      if (queue.length === 0) {
        console.log('[OfflineQueue] Queue is empty');
        return;
      }
      
      console.log(`[OfflineQueue] Syncing ${queue.length} operations...`);
      
      let successCount = 0;
      let failCount = 0;
      
      for (const item of queue) {
        try {
          await processQueueItem(item);
          successCount++;
          await removeSyncQueueItem(item.id);
        } catch (error) {
          failCount++;
          console.error('[OfflineQueue] Failed to process item:', item.id, error);
          
          // Increment retries
          item.retries++;
          item.lastError = error instanceof Error ? error.message : 'Unknown error';
          
          if (item.retries >= MAX_RETRIES) {
            console.error('[OfflineQueue] Max retries reached, removing item:', item.id);
            await removeSyncQueueItem(item.id);
          } else {
            // Update item with incremented retries
            await queueSyncOperation(item);
            
            // Wait before next retry
            await new Promise(resolve => setTimeout(resolve, RETRY_DELAY * item.retries));
          }
        }
      }
      
      console.log(`[OfflineQueue] Sync complete: ${successCount} success, ${failCount} failed`);
      
      await loadQueue();
      
    } catch (error) {
      console.error('[OfflineQueue] Sync failed:', error);
    } finally {
      syncingRef.current = false;
      setIsSyncing(false);
    }
  }, [isOnline, loadQueue]);
  
  // Process single queue item
  const processQueueItem = async (item: SyncQueueItem): Promise<void> => {
    console.log('[OfflineQueue] Processing:', item.id, item.operation, item.url);
    
    const response = await fetch(item.url, {
      method: item.method,
      headers: {
        'Content-Type': 'application/json',
        ...item.headers
      },
      body: item.data ? JSON.stringify(item.data) : undefined
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }
    
    console.log('[OfflineQueue] Item processed successfully:', item.id);
  };
  
  // Clear queue
  const clearQueue = useCallback(async () => {
    try {
      await clearSyncQueue();
      await loadQueue();
      console.log('[OfflineQueue] Queue cleared');
    } catch (error) {
      console.error('[OfflineQueue] Failed to clear queue:', error);
      throw error;
    }
  }, [loadQueue]);
  
  // Retry specific item
  const retry = useCallback(async (id: string) => {
    try {
      const queue = await getSyncQueue();
      const item = queue.find(op => op.id === id);
      
      if (!item) {
        console.warn('[OfflineQueue] Item not found:', id);
        return;
      }
      
      if (!isOnline) {
        console.warn('[OfflineQueue] Cannot retry while offline');
        return;
      }
      
      console.log('[OfflineQueue] Retrying item:', id);
      
      await processQueueItem(item);
      await removeSyncQueueItem(id);
      await loadQueue();
      
      console.log('[OfflineQueue] Retry successful:', id);
      
    } catch (error) {
      console.error('[OfflineQueue] Retry failed:', id, error);
      throw error;
    }
  }, [isOnline, loadQueue]);
  
  return {
    queueSize,
    isSyncing,
    pendingOperations,
    enqueue,
    sync,
    clearQueue,
    retry
  };
}
