// Sync Manager - Coordinates background sync and conflict resolution

import {
  indexedDB,
  STORES,
  StoredDocument,
  AnalyticsEvent,
  getSyncQueue,
  removeSyncQueueItem,
  queueSyncOperation,
  getUnsyncedAnalytics,
  getPendingDocuments,
  saveDocument
} from './indexedDB';

export interface SyncResult {
  success: boolean;
  synced: number;
  failed: number;
  conflicts: number;
  errors: string[];
}

export interface ConflictResolution {
  strategy: 'local' | 'remote' | 'merge' | 'manual';
  document?: StoredDocument;
}

class SyncManager {
  private isSyncing = false;
  private syncCallbacks: Array<(result: SyncResult) => void> = [];
  
  // Register sync callback
  onSync(callback: (result: SyncResult) => void): () => void {
    this.syncCallbacks.push(callback);
    return () => {
      this.syncCallbacks = this.syncCallbacks.filter(cb => cb !== callback);
    };
  }
  
  // Trigger sync callbacks
  private notifySyncComplete(result: SyncResult): void {
    this.syncCallbacks.forEach(callback => {
      try {
        callback(result);
      } catch (error) {
        console.error('[SyncManager] Callback error:', error);
      }
    });
  }
  
  // Check if sync is in progress
  isSyncInProgress(): boolean {
    return this.isSyncing;
  }
  
  // Full sync - documents + analytics + queue
  async syncAll(): Promise<SyncResult> {
    if (this.isSyncing) {
      console.warn('[SyncManager] Sync already in progress');
      throw new Error('Sync already in progress');
    }
    
    this.isSyncing = true;
    
    const result: SyncResult = {
      success: true,
      synced: 0,
      failed: 0,
      conflicts: 0,
      errors: []
    };
    
    try {
      console.log('[SyncManager] Starting full sync...');
      
      // 1. Sync analytics (low priority, batch)
      const analyticsResult = await this.syncAnalytics();
      result.synced += analyticsResult.synced;
      result.failed += analyticsResult.failed;
      result.errors.push(...analyticsResult.errors);
      
      // 2. Sync documents (high priority, individual)
      const documentsResult = await this.syncDocuments();
      result.synced += documentsResult.synced;
      result.failed += documentsResult.failed;
      result.conflicts += documentsResult.conflicts;
      result.errors.push(...documentsResult.errors);
      
      // 3. Process sync queue (pending operations)
      const queueResult = await this.processSyncQueue();
      result.synced += queueResult.synced;
      result.failed += queueResult.failed;
      result.errors.push(...queueResult.errors);
      
      result.success = result.failed === 0 && result.conflicts === 0;
      
      console.log('[SyncManager] Sync complete:', result);
      
      this.notifySyncComplete(result);
      
      return result;
      
    } catch (error) {
      console.error('[SyncManager] Sync failed:', error);
      result.success = false;
      result.errors.push(error instanceof Error ? error.message : 'Unknown error');
      return result;
    } finally {
      this.isSyncing = false;
    }
  }
  
  // Sync analytics events
  private async syncAnalytics(): Promise<SyncResult> {
    const result: SyncResult = {
      success: true,
      synced: 0,
      failed: 0,
      conflicts: 0,
      errors: []
    };
    
    try {
      const events = await getUnsyncedAnalytics();
      
      if (events.length === 0) {
        console.log('[SyncManager] No analytics to sync');
        return result;
      }
      
      console.log(`[SyncManager] Syncing ${events.length} analytics events...`);
      
      // Batch send analytics
      const response = await fetch('/api/analytics/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events })
      });
      
      if (!response.ok) {
        throw new Error(`Analytics sync failed: ${response.status}`);
      }
      
      // Mark all as synced
      for (const event of events) {
        event.synced = true;
        await indexedDB.put(STORES.ANALYTICS, event);
      }
      
      result.synced = events.length;
      console.log(`[SyncManager] Synced ${events.length} analytics events`);
      
    } catch (error) {
      console.error('[SyncManager] Analytics sync failed:', error);
      result.failed = 1;
      result.errors.push(error instanceof Error ? error.message : 'Analytics sync failed');
    }
    
    return result;
  }
  
  // Sync documents
  private async syncDocuments(): Promise<SyncResult> {
    const result: SyncResult = {
      success: true,
      synced: 0,
      failed: 0,
      conflicts: 0,
      errors: []
    };
    
    try {
      const pendingDocs = await getPendingDocuments();
      
      if (pendingDocs.length === 0) {
        console.log('[SyncManager] No documents to sync');
        return result;
      }
      
      console.log(`[SyncManager] Syncing ${pendingDocs.length} documents...`);
      
      for (const doc of pendingDocs) {
        try {
          const syncResult = await this.syncDocument(doc);
          
          if (syncResult.success) {
            result.synced++;
          } else if (syncResult.conflict) {
            result.conflicts++;
            result.errors.push(`Conflict: ${doc.id}`);
          } else {
            result.failed++;
            result.errors.push(`Failed: ${doc.id}`);
          }
        } catch (error) {
          result.failed++;
          result.errors.push(`Error syncing ${doc.id}: ${error instanceof Error ? error.message : 'Unknown'}`);
        }
      }
      
      console.log(`[SyncManager] Documents sync: ${result.synced} synced, ${result.conflicts} conflicts, ${result.failed} failed`);
      
    } catch (error) {
      console.error('[SyncManager] Documents sync failed:', error);
      result.errors.push(error instanceof Error ? error.message : 'Documents sync failed');
    }
    
    return result;
  }
  
  // Sync single document
  private async syncDocument(doc: StoredDocument): Promise<{ success: boolean; conflict: boolean }> {
    try {
      // Fetch current version from server
      const response = await fetch(`/api/documents/${doc.id}`);
      
      if (response.status === 404) {
        // Document doesn't exist on server - create it
        const createResponse = await fetch('/api/documents', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(doc)
        });
        
        if (!createResponse.ok) {
          throw new Error(`Create failed: ${createResponse.status}`);
        }
        
        doc.syncStatus = 'synced';
        await saveDocument(doc);
        
        return { success: true, conflict: false };
      }
      
      if (!response.ok) {
        throw new Error(`Fetch failed: ${response.status}`);
      }
      
      const serverDoc: StoredDocument = await response.json();
      
      // Check for conflicts (server version newer than local)
      if (serverDoc.version > doc.version) {
        console.warn('[SyncManager] Conflict detected:', doc.id);
        
        // Auto-resolve conflict (server wins by default)
        const resolution = this.resolveConflict(doc, serverDoc);
        
        if (resolution.strategy === 'remote') {
          // Accept server version
          await saveDocument(serverDoc);
          return { success: false, conflict: true };
        }
        
        if (resolution.strategy === 'local' && resolution.document) {
          // Push local version (force update)
          const updateResponse = await fetch(`/api/documents/${doc.id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(resolution.document)
          });
          
          if (!updateResponse.ok) {
            throw new Error(`Update failed: ${updateResponse.status}`);
          }
          
          resolution.document.syncStatus = 'synced';
          await saveDocument(resolution.document);
          
          return { success: true, conflict: false };
        }
      }
      
      // No conflict - push local version
      const updateResponse = await fetch(`/api/documents/${doc.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(doc)
      });
      
      if (!updateResponse.ok) {
        throw new Error(`Update failed: ${updateResponse.status}`);
      }
      
      doc.syncStatus = 'synced';
      await saveDocument(doc);
      
      return { success: true, conflict: false };
      
    } catch (error) {
      console.error('[SyncManager] Document sync failed:', doc.id, error);
      doc.syncStatus = 'failed';
      await saveDocument(doc);
      return { success: false, conflict: false };
    }
  }
  
  // Resolve conflict between local and server documents
  private resolveConflict(local: StoredDocument, remote: StoredDocument): ConflictResolution {
    // Simple strategy: most recent wins
    if (local.updatedAt > remote.updatedAt) {
      console.log('[SyncManager] Conflict: local wins (more recent)');
      return { strategy: 'local', document: local };
    }
    
    console.log('[SyncManager] Conflict: remote wins (more recent)');
    return { strategy: 'remote', document: remote };
  }
  
  // Process sync queue
  private async processSyncQueue(): Promise<SyncResult> {
    const result: SyncResult = {
      success: true,
      synced: 0,
      failed: 0,
      conflicts: 0,
      errors: []
    };
    
    try {
      const queue = await getSyncQueue();
      
      if (queue.length === 0) {
        console.log('[SyncManager] Sync queue is empty');
        return result;
      }
      
      console.log(`[SyncManager] Processing ${queue.length} queued operations...`);
      
      for (const item of queue) {
        try {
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
          
          await removeSyncQueueItem(item.id);
          result.synced++;
          
        } catch (error) {
          item.retries++;
          
          if (item.retries >= 3) {
            console.error('[SyncManager] Max retries reached:', item.id);
            await removeSyncQueueItem(item.id);
            result.failed++;
          } else {
            item.lastError = error instanceof Error ? error.message : 'Unknown error';
            await queueSyncOperation(item);
            result.failed++;
          }
          
          result.errors.push(`Queue item ${item.id}: ${error instanceof Error ? error.message : 'Unknown'}`);
        }
      }
      
      console.log(`[SyncManager] Queue processed: ${result.synced} synced, ${result.failed} failed`);
      
    } catch (error) {
      console.error('[SyncManager] Queue processing failed:', error);
      result.errors.push(error instanceof Error ? error.message : 'Queue processing failed');
    }
    
    return result;
  }
}

// Singleton instance
export const syncManager = new SyncManager();
