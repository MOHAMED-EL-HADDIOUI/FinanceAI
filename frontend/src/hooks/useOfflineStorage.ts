import { useState, useEffect, useCallback } from 'react';
import { usePWA } from './usePWA';
import {
  indexedDB,
  STORES,
  StoredDocument,
  saveDocument,
  getDocument,
  getAllDocuments,
  deleteDocument
} from '../lib/indexedDB';

interface UseOfflineStorageReturn<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
  save: (data: T) => Promise<void>;
  remove: () => Promise<void>;
  refresh: () => Promise<void>;
}

/**
 * Hook for offline-first storage with automatic sync
 * 
 * @example
 * ```tsx
 * const { data, save, isLoading } = useOfflineStorage<Document>('doc-123');
 * 
 * // Save document (works offline)
 * await save({
 *   id: 'doc-123',
 *   title: 'My Document',
 *   content: '...',
 *   syncStatus: 'pending'
 * });
 * ```
 */
export function useOfflineStorage<T extends { id: string }>(
  key: string,
  storeName: typeof STORES[keyof typeof STORES] = STORES.DOCUMENTS
): UseOfflineStorageReturn<T> {
  const { isOnline } = usePWA();
  const [data, setData] = useState<T | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  
  // Load data on mount
  useEffect(() => {
    loadData();
  }, [key, storeName]);
  
  // Load data from IndexedDB
  const loadData = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      
      const item = await indexedDB.get<T>(storeName, key);
      setData(item);
      
    } catch (err) {
      console.error('[OfflineStorage] Load failed:', err);
      setError(err instanceof Error ? err : new Error('Load failed'));
    } finally {
      setIsLoading(false);
    }
  }, [key, storeName]);
  
  // Save data
  const save = useCallback(async (newData: T) => {
    try {
      setError(null);
      
      await indexedDB.put(storeName, newData);
      setData(newData);
      
      console.log('[OfflineStorage] Saved:', key);
      
    } catch (err) {
      console.error('[OfflineStorage] Save failed:', err);
      const error = err instanceof Error ? err : new Error('Save failed');
      setError(error);
      throw error;
    }
  }, [key, storeName]);
  
  // Remove data
  const remove = useCallback(async () => {
    try {
      setError(null);
      
      await indexedDB.delete(storeName, key);
      setData(null);
      
      console.log('[OfflineStorage] Removed:', key);
      
    } catch (err) {
      console.error('[OfflineStorage] Remove failed:', err);
      const error = err instanceof Error ? err : new Error('Remove failed');
      setError(error);
      throw error;
    }
  }, [key, storeName]);
  
  // Refresh data
  const refresh = useCallback(async () => {
    await loadData();
  }, [loadData]);
  
  return {
    data,
    isLoading,
    error,
    save,
    remove,
    refresh
  };
}

/**
 * Hook for offline document list with automatic sync
 */
export function useOfflineDocuments() {
  const { isOnline } = usePWA();
  const [documents, setDocuments] = useState<StoredDocument[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  
  useEffect(() => {
    loadDocuments();
  }, []);
  
  const loadDocuments = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      
      const docs = await getAllDocuments();
      setDocuments(docs);
      
    } catch (err) {
      console.error('[OfflineDocuments] Load failed:', err);
      setError(err instanceof Error ? err : new Error('Load failed'));
    } finally {
      setIsLoading(false);
    }
  }, []);
  
  const createDocument = useCallback(async (doc: StoredDocument) => {
    try {
      await saveDocument(doc);
      await loadDocuments();
      console.log('[OfflineDocuments] Created:', doc.id);
    } catch (err) {
      console.error('[OfflineDocuments] Create failed:', err);
      throw err;
    }
  }, [loadDocuments]);
  
  const updateDocument = useCallback(async (doc: StoredDocument) => {
    try {
      doc.updatedAt = Date.now();
      doc.version++;
      doc.syncStatus = 'pending';
      
      await saveDocument(doc);
      await loadDocuments();
      
      console.log('[OfflineDocuments] Updated:', doc.id);
    } catch (err) {
      console.error('[OfflineDocuments] Update failed:', err);
      throw err;
    }
  }, [loadDocuments]);
  
  const removeDocument = useCallback(async (id: string) => {
    try {
      await deleteDocument(id);
      await loadDocuments();
      console.log('[OfflineDocuments] Deleted:', id);
    } catch (err) {
      console.error('[OfflineDocuments] Delete failed:', err);
      throw err;
    }
  }, [loadDocuments]);
  
  const refresh = useCallback(async () => {
    await loadDocuments();
  }, [loadDocuments]);
  
  return {
    documents,
    isLoading,
    error,
    createDocument,
    updateDocument,
    removeDocument,
    refresh
  };
}
