// IndexedDB Manager - Structured offline storage
// Stores documents, analytics events, user data, and sync queue

const DB_NAME = 'FinanceAI';
const DB_VERSION = 1;

// Store names
export const STORES = {
  DOCUMENTS: 'documents',
  ANALYTICS: 'analytics',
  USER_DATA: 'userData',
  SYNC_QUEUE: 'syncQueue',
  CACHE_METADATA: 'cacheMetadata'
} as const;

export type StoreName = typeof STORES[keyof typeof STORES];

// Document interface
export interface StoredDocument {
  id: string;
  title: string;
  content: string;
  type: string;
  tags: string[];
  createdAt: number;
  updatedAt: number;
  syncStatus: 'synced' | 'pending' | 'failed';
  version: number;
}

// Analytics event interface
export interface AnalyticsEvent {
  id: string;
  event: string;
  properties: Record<string, any>;
  timestamp: number;
  synced: boolean;
}

// User data interface
export interface UserData {
  key: string;
  value: any;
  updatedAt: number;
}

// Sync queue item interface
export interface SyncQueueItem {
  id: string;
  operation: 'create' | 'update' | 'delete';
  storeName: StoreName;
  entityId: string;
  data: any;
  url: string;
  method: string;
  headers: Record<string, string>;
  timestamp: number;
  retries: number;
  lastError?: string;
}

// Cache metadata interface
export interface CacheMetadata {
  key: string;
  expiresAt: number;
  size: number;
}

class IndexedDBManager {
  private db: IDBDatabase | null = null;
  private initPromise: Promise<IDBDatabase> | null = null;
  
  // Initialize database
  async init(): Promise<IDBDatabase> {
    if (this.db) {
      return this.db;
    }
    
    if (this.initPromise) {
      return this.initPromise;
    }
    
    this.initPromise = new Promise((resolve, reject) => {
      const request = window.indexedDB.open(DB_NAME, DB_VERSION);
      
      request.onerror = () => {
        console.error('[IndexedDB] Failed to open:', request.error);
        reject(request.error);
      };
      
      request.onsuccess = () => {
        this.db = request.result;
        console.log('[IndexedDB] Opened successfully');
        resolve(this.db);
      };
      
      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;
        console.log('[IndexedDB] Upgrading schema...');
        
        // Documents store
        if (!db.objectStoreNames.contains(STORES.DOCUMENTS)) {
          const documentsStore = db.createObjectStore(STORES.DOCUMENTS, { keyPath: 'id' });
          documentsStore.createIndex('syncStatus', 'syncStatus', { unique: false });
          documentsStore.createIndex('updatedAt', 'updatedAt', { unique: false });
          documentsStore.createIndex('type', 'type', { unique: false });
        }
        
        // Analytics store
        if (!db.objectStoreNames.contains(STORES.ANALYTICS)) {
          const analyticsStore = db.createObjectStore(STORES.ANALYTICS, { keyPath: 'id' });
          analyticsStore.createIndex('synced', 'synced', { unique: false });
          analyticsStore.createIndex('timestamp', 'timestamp', { unique: false });
        }
        
        // User data store
        if (!db.objectStoreNames.contains(STORES.USER_DATA)) {
          db.createObjectStore(STORES.USER_DATA, { keyPath: 'key' });
        }
        
        // Sync queue store
        if (!db.objectStoreNames.contains(STORES.SYNC_QUEUE)) {
          const syncQueueStore = db.createObjectStore(STORES.SYNC_QUEUE, { keyPath: 'id' });
          syncQueueStore.createIndex('timestamp', 'timestamp', { unique: false });
          syncQueueStore.createIndex('operation', 'operation', { unique: false });
        }
        
        // Cache metadata store
        if (!db.objectStoreNames.contains(STORES.CACHE_METADATA)) {
          const cacheMetadataStore = db.createObjectStore(STORES.CACHE_METADATA, { keyPath: 'key' });
          cacheMetadataStore.createIndex('expiresAt', 'expiresAt', { unique: false });
        }
      };
    });
    
    return this.initPromise;
  }
  
  // Get single item by key
  async get<T = any>(storeName: StoreName, key: string): Promise<T | null> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readonly');
      const store = transaction.objectStore(storeName);
      const request = store.get(key);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result || null);
    });
  }
  
  // Get all items
  async getAll<T = any>(storeName: StoreName): Promise<T[]> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readonly');
      const store = transaction.objectStore(storeName);
      const request = store.getAll();
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result);
    });
  }
  
  // Get items by index
  async getByIndex<T = any>(
    storeName: StoreName,
    indexName: string,
    value: any
  ): Promise<T[]> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readonly');
      const store = transaction.objectStore(storeName);
      const index = store.index(indexName);
      const request = index.getAll(value);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result);
    });
  }
  
  // Put (add or update) item
  async put<T = any>(storeName: StoreName, item: T): Promise<void> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readwrite');
      const store = transaction.objectStore(storeName);
      const request = store.put(item);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  }
  
  // Add item (fails if key exists)
  async add<T = any>(storeName: StoreName, item: T): Promise<void> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readwrite');
      const store = transaction.objectStore(storeName);
      const request = store.add(item);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  }
  
  // Delete item
  async delete(storeName: StoreName, key: string): Promise<void> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readwrite');
      const store = transaction.objectStore(storeName);
      const request = store.delete(key);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  }
  
  // Clear store
  async clear(storeName: StoreName): Promise<void> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readwrite');
      const store = transaction.objectStore(storeName);
      const request = store.clear();
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve();
    });
  }
  
  // Count items
  async count(storeName: StoreName): Promise<number> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readonly');
      const store = transaction.objectStore(storeName);
      const request = store.count();
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result);
    });
  }
  
  // Batch operations
  async putBatch<T = any>(storeName: StoreName, items: T[]): Promise<void> {
    const db = await this.init();
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([storeName], 'readwrite');
      const store = transaction.objectStore(storeName);
      
      transaction.onerror = () => reject(transaction.error);
      transaction.oncomplete = () => resolve();
      
      for (const item of items) {
        store.put(item);
      }
    });
  }
  
  // Delete expired cache metadata
  async deleteExpiredCache(): Promise<number> {
    const db = await this.init();
    const now = Date.now();
    let deletedCount = 0;
    
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([STORES.CACHE_METADATA], 'readwrite');
      const store = transaction.objectStore(STORES.CACHE_METADATA);
      const index = store.index('expiresAt');
      const range = IDBKeyRange.upperBound(now);
      const request = index.openCursor(range);
      
      request.onerror = () => reject(request.error);
      
      request.onsuccess = (event) => {
        const cursor = (event.target as IDBRequest).result;
        if (cursor) {
          cursor.delete();
          deletedCount++;
          cursor.continue();
        } else {
          resolve(deletedCount);
        }
      };
    });
  }
  
  // Get database size estimate
  async getStorageEstimate(): Promise<{ usage: number; quota: number; percentage: number }> {
    if ('storage' in navigator && 'estimate' in navigator.storage) {
      const estimate = await navigator.storage.estimate();
      return {
        usage: estimate.usage || 0,
        quota: estimate.quota || 0,
        percentage: estimate.quota ? ((estimate.usage || 0) / estimate.quota) * 100 : 0
      };
    }
    return { usage: 0, quota: 0, percentage: 0 };
  }
  
  // Close database
  close(): void {
    if (this.db) {
      this.db.close();
      this.db = null;
      this.initPromise = null;
    }
  }
}

// Singleton instance
export const indexedDB = new IndexedDBManager();

// Utility functions
export async function saveDocument(document: StoredDocument): Promise<void> {
  await indexedDB.put(STORES.DOCUMENTS, document);
}

export async function getDocument(id: string): Promise<StoredDocument | null> {
  return indexedDB.get<StoredDocument>(STORES.DOCUMENTS, id);
}

export async function getAllDocuments(): Promise<StoredDocument[]> {
  return indexedDB.getAll<StoredDocument>(STORES.DOCUMENTS);
}

export async function getPendingDocuments(): Promise<StoredDocument[]> {
  return indexedDB.getByIndex<StoredDocument>(STORES.DOCUMENTS, 'syncStatus', 'pending');
}

export async function deleteDocument(id: string): Promise<void> {
  await indexedDB.delete(STORES.DOCUMENTS, id);
}

export async function trackAnalytics(event: AnalyticsEvent): Promise<void> {
  await indexedDB.put(STORES.ANALYTICS, event);
}

export async function getUnsyncedAnalytics(): Promise<AnalyticsEvent[]> {
  return indexedDB.getByIndex<AnalyticsEvent>(STORES.ANALYTICS, 'synced', false);
}

export async function queueSyncOperation(item: SyncQueueItem): Promise<void> {
  await indexedDB.put(STORES.SYNC_QUEUE, item);
}

export async function getSyncQueue(): Promise<SyncQueueItem[]> {
  return indexedDB.getAll<SyncQueueItem>(STORES.SYNC_QUEUE);
}

export async function removeSyncQueueItem(id: string): Promise<void> {
  await indexedDB.delete(STORES.SYNC_QUEUE, id);
}

export async function clearSyncQueue(): Promise<void> {
  await indexedDB.clear(STORES.SYNC_QUEUE);
}
