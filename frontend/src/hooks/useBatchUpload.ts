/**
 * Batch Upload Hook
 * Manages multi-file uploads with progress tracking
 */
import { useState, useCallback } from 'react';
import { API } from '../lib/config';

export interface BatchFile {
  id: string;
  file: File;
  status: 'pending' | 'uploading' | 'processing' | 'completed' | 'failed' | 'skipped';
  progress: number;
  error?: string;
  documentId?: string;
  ocrConfidence?: number;
  processingStages?: {
    upload: boolean;
    validation: boolean;
    ocr: boolean | string;
    tables: boolean | string;
    categorization: boolean | string;
    indexing: boolean;
  };
}

export interface BatchUploadState {
  batchId?: string;
  files: BatchFile[];
  status: 'idle' | 'uploading' | 'processing' | 'completed' | 'failed';
  overallProgress: number;
  completedFiles: number;
  failedFiles: number;
}

export function useBatchUpload(token: string) {
  const [state, setState] = useState<BatchUploadState>({
    files: [],
    status: 'idle',
    overallProgress: 0,
    completedFiles: 0,
    failedFiles: 0,
  });

  const [polling, setPolling] = useState<NodeJS.Timeout | null>(null);

  const uploadBatch = useCallback(async (files: File[]) => {
    if (!token) {
      throw new Error('Authentication required');
    }

    // Initialize state
    const batchFiles: BatchFile[] = files.map((file, index) => ({
      id: `temp-${index}`,
      file,
      status: 'pending',
      progress: 0,
    }));

    setState({
      files: batchFiles,
      status: 'uploading',
      overallProgress: 0,
      completedFiles: 0,
      failedFiles: 0,
    });

    try {
      // Create FormData
      const formData = new FormData();
      files.forEach((file) => {
        formData.append('files', file);
      });

      // Upload
      const response = await fetch(`${API}/api/v1/documents/batch`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Upload failed: ${response.status}`);
      }

      const result = await response.json();

      // Update with server IDs
      setState((prev) => ({
        ...prev,
        batchId: result.batch_id,
        files: prev.files.map((f, i) => ({
          ...f,
          id: result.files[i]?.id || f.id,
          status: result.files[i] ? 'processing' : 'skipped',
        })),
        status: 'processing',
      }));

      // Start polling for progress
      startPolling(result.batch_id);

      return result;
    } catch (error: any) {
      setState((prev) => ({
        ...prev,
        status: 'failed',
        files: prev.files.map((f) => ({
          ...f,
          status: 'failed',
          error: error.message,
        })),
      }));
      throw error;
    }
  }, [token]);

  const startPolling = useCallback((batchId: string) => {
    if (polling) clearInterval(polling);

    const interval = setInterval(async () => {
      try {
        const response = await fetch(`${API}/api/v1/documents/batch/${batchId}/status`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        if (!response.ok) return;

        const data = await response.json();

        // Update state
        setState((prev) => ({
          ...prev,
          overallProgress: data.progress_percentage || 0,
          completedFiles: data.completed_files || 0,
          failedFiles: data.failed_files || 0,
          files: prev.files.map((f) => {
            const serverFile = data.items?.find((item: any) => item.id === f.id);
            if (!serverFile) return f;

            return {
              ...f,
              status: serverFile.status,
              progress: serverFile.progress || 0,
              error: serverFile.error_message,
              documentId: serverFile.document_id,
              processingStages: serverFile.processing_stages,
            };
          }),
        }));

        // Check if complete
        if (data.status === 'completed' || data.status === 'failed') {
          clearInterval(interval);
          setPolling(null);
          setState((prev) => ({
            ...prev,
            status: data.status,
          }));
        }
      } catch (error) {
        console.error('Polling error:', error);
      }
    }, 2000); // Poll every 2 seconds

    setPolling(interval);
  }, [token, polling]);

  const retryFailed = useCallback(async () => {
    if (!state.batchId || !token) return;

    try {
      const response = await fetch(`${API}/api/v1/documents/batch/${state.batchId}/retry`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!response.ok) {
        throw new Error('Retry failed');
      }

      // Restart polling
      startPolling(state.batchId);
    } catch (error) {
      console.error('Retry error:', error);
    }
  }, [state.batchId, token, startPolling]);

  const cancelBatch = useCallback(async () => {
    if (!state.batchId || !token) return;

    try {
      await fetch(`${API}/api/v1/documents/batch/${state.batchId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });

      if (polling) {
        clearInterval(polling);
        setPolling(null);
      }

      setState((prev) => ({
        ...prev,
        status: 'idle',
      }));
    } catch (error) {
      console.error('Cancel error:', error);
    }
  }, [state.batchId, token, polling]);

  const reset = useCallback(() => {
    if (polling) {
      clearInterval(polling);
      setPolling(null);
    }
    setState({
      files: [],
      status: 'idle',
      overallProgress: 0,
      completedFiles: 0,
      failedFiles: 0,
    });
  }, [polling]);

  return {
    state,
    uploadBatch,
    retryFailed,
    cancelBatch,
    reset,
  };
}
