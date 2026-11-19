import { useState, useCallback } from 'react';
import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Types
export interface DocumentVersion {
  id: string;
  document_id: string;
  version_number: number;
  content?: string;
  content_hash: string;
  content_size: number;
  metadata: Record<string, any>;
  version_type: 'auto' | 'manual' | 'merge' | 'conflict';
  description?: string;
  tags: string[];
  created_by: string;
  created_at: string;
  changes_summary: {
    lines_added: number;
    lines_removed: number;
    lines_changed: number;
    chars_added: number;
    chars_removed: number;
  };
  parent_version_id?: string;
  is_current: boolean;
  is_tagged: boolean;
  is_conflict_resolved: boolean;
}

export interface VersionTag {
  id: string;
  version_id: string;
  name: string;
  description?: string;
  color: string;
  created_by: string;
  created_at: string;
}

export interface VersionDiff {
  id: string;
  version_id: string;
  compared_to_version_id: string;
  diff_type: 'unified' | 'split' | 'inline';
  diff_content: { lines: any[] };
  lines_added: number;
  lines_removed: number;
  lines_changed: number;
  chars_added: number;
  chars_removed: number;
  generated_at: string;
  generated_by: string;
}

export interface VersionConflict {
  id: string;
  document_id: string;
  version_a_id: string;
  version_b_id: string;
  base_version_id?: string;
  conflict_regions: any[];
  conflict_type: 'content' | 'metadata' | 'both';
  is_resolved: boolean;
  resolved_version_id?: string;
  resolution_strategy?: 'accept_a' | 'accept_b' | 'manual' | 'merged';
  detected_at: string;
  resolved_at?: string;
  resolved_by?: string;
}

interface VersionState {
  versions: DocumentVersion[];
  currentVersion: DocumentVersion | null;
  diff: VersionDiff | null;
  conflicts: VersionConflict[];
  loading: boolean;
  error: string | null;
}

export const useVersions = (documentId?: string) => {
  const [state, setState] = useState<VersionState>({
    versions: [],
    currentVersion: null,
    diff: null,
    conflicts: [],
    loading: false,
    error: null,
  });

  // Create version
  const createVersion = useCallback(async (data: {
    document_id: string;
    content: string;
    version_type?: 'auto' | 'manual';
    description?: string;
    tags?: string[];
  }) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DocumentVersion>(
        `${API_BASE}/api/v1/versions/`,
        data,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        versions: [response.data, ...prev.versions],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to create version';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get version
  const getVersion = useCallback(async (versionId: string, includeContent = true) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<DocumentVersion>(
        `${API_BASE}/api/v1/versions/${versionId}`,
        {
          params: { include_content: includeContent },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ ...prev, loading: false }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to get version';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // List versions
  const listVersions = useCallback(async (
    docId: string,
    options: { limit?: number; offset?: number; includeContent?: boolean } = {}
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<{ versions: DocumentVersion[] }>(
        `${API_BASE}/api/v1/versions/document/${docId}/versions`,
        {
          params: {
            limit: options.limit || 50,
            offset: options.offset || 0,
            include_content: options.includeContent || false,
          },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({
        ...prev,
        versions: response.data.versions,
        loading: false,
      }));
      return response.data.versions;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to list versions';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Get current version
  const getCurrentVersion = useCallback(async (docId: string, includeContent = true) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<DocumentVersion>(
        `${API_BASE}/api/v1/versions/document/${docId}/current`,
        {
          params: { include_content: includeContent },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({
        ...prev,
        currentVersion: response.data,
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to get current version';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Restore version
  const restoreVersion = useCallback(async (versionId: string, description?: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DocumentVersion>(
        `${API_BASE}/api/v1/versions/${versionId}/restore`,
        { description },
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentVersion: response.data,
        versions: [response.data, ...prev.versions],
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to restore version';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Generate diff
  const generateDiff = useCallback(async (
    versionId: string,
    comparedToVersionId: string,
    diffType: 'unified' | 'split' | 'inline' = 'unified'
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<VersionDiff>(
        `${API_BASE}/api/v1/versions/${versionId}/diff/${comparedToVersionId}`,
        {
          params: { diff_type: diffType },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({
        ...prev,
        diff: response.data,
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to generate diff';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Add tag
  const addTag = useCallback(async (versionId: string, data: {
    name: string;
    description?: string;
    color?: string;
  }) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<VersionTag>(
        `${API_BASE}/api/v1/versions/${versionId}/tags`,
        data,
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({ ...prev, loading: false }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to add tag';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Detect conflict
  const detectConflict = useCallback(async (
    docId: string,
    versionAId: string,
    versionBId: string,
    baseVersionId?: string
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<{ conflict: VersionConflict | null }>(
        `${API_BASE}/api/v1/versions/conflicts/detect`,
        null,
        {
          params: {
            document_id: docId,
            version_a_id: versionAId,
            version_b_id: versionBId,
            base_version_id: baseVersionId,
          },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({ ...prev, loading: false }));
      return response.data.conflict;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to detect conflict';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Resolve conflict
  const resolveConflict = useCallback(async (
    conflictId: string,
    resolutionStrategy: 'accept_a' | 'accept_b' | 'manual',
    manualContent?: string
  ) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.post<DocumentVersion>(
        `${API_BASE}/api/v1/versions/conflicts/${conflictId}/resolve`,
        {
          resolution_strategy: resolutionStrategy,
          manual_content: manualContent,
        },
        { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } }
      );
      setState(prev => ({
        ...prev,
        currentVersion: response.data,
        loading: false,
      }));
      return response.data;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to resolve conflict';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // List conflicts
  const listConflicts = useCallback(async (docId: string, includeResolved = false) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await axios.get<{ conflicts: VersionConflict[] }>(
        `${API_BASE}/api/v1/versions/conflicts/document/${docId}`,
        {
          params: { include_resolved: includeResolved },
          headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
        }
      );
      setState(prev => ({
        ...prev,
        conflicts: response.data.conflicts,
        loading: false,
      }));
      return response.data.conflicts;
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || 'Failed to list conflicts';
      setState(prev => ({ ...prev, error: errorMsg, loading: false }));
      throw error;
    }
  }, []);

  // Clear error
  const clearError = useCallback(() => {
    setState(prev => ({ ...prev, error: null }));
  }, []);

  return {
    ...state,
    createVersion,
    getVersion,
    listVersions,
    getCurrentVersion,
    restoreVersion,
    generateDiff,
    addTag,
    detectConflict,
    resolveConflict,
    listConflicts,
    clearError,
  };
};
