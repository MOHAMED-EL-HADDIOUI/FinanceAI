import { useState, useEffect, useCallback } from 'react';
import { api } from '../lib/api';
import { useWebSocket } from './useWebSocket';

export interface Comment {
  id: string;
  document_id: string;
  parent_id?: string;
  user_id: string;
  content: string;
  comment_type: 'regular' | 'suggestion' | 'question' | 'issue';
  location_start?: number;
  location_end?: number;
  location_context?: string;
  is_resolved: boolean;
  resolved_by?: string;
  resolved_at?: string;
  is_pinned: boolean;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
  author?: {
    id: string;
    email: string;
    full_name?: string;
  };
  replies?: Comment[];
  reply_count?: number;
  reactions?: {
    emoji: string;
    count: number;
    users: string[];
  }[];
}

export interface CommentStats {
  total_comments: number;
  resolved: number;
  unresolved: number;
  by_type: Record<string, number>;
}

interface UseCommentsOptions {
  documentId: string;
  commentType?: string;
  isResolved?: boolean;
  onlyRoot?: boolean;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

interface UseCommentsReturn {
  comments: Comment[];
  stats: CommentStats | null;
  loading: boolean;
  error: string | null;
  createComment: (data: CreateCommentData) => Promise<Comment | null>;
  updateComment: (id: string, data: UpdateCommentData) => Promise<Comment | null>;
  deleteComment: (id: string) => Promise<boolean>;
  resolveComment: (id: string, resolved: boolean) => Promise<Comment | null>;
  pinComment: (id: string, pinned: boolean) => Promise<Comment | null>;
  addReaction: (commentId: string, emoji: string) => Promise<boolean>;
  removeReaction: (commentId: string, emoji: string) => Promise<boolean>;
  searchComments: (query: string) => Promise<Comment[]>;
  refresh: () => Promise<void>;
}

interface CreateCommentData {
  content: string;
  comment_type?: 'regular' | 'suggestion' | 'question' | 'issue';
  parent_id?: string;
  location_start?: number;
  location_end?: number;
  location_context?: string;
}

interface UpdateCommentData {
  content?: string;
  comment_type?: 'regular' | 'suggestion' | 'question' | 'issue';
}

export const useComments = (options: UseCommentsOptions): UseCommentsReturn => {
  const {
    documentId,
    commentType,
    isResolved,
    onlyRoot = true,
    autoRefresh = true,
    refreshInterval = 30000,
  } = options;

  const [comments, setComments] = useState<Comment[]>([]);
  const [stats, setStats] = useState<CommentStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // WebSocket for real-time updates
  const { connected, subscribe } = useWebSocket(`/api/v1/ws/document/${documentId}`);

  const fetchComments = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const params: Record<string, any> = {
        only_root: onlyRoot,
        limit: 100,
      };

      if (commentType) params.comment_type = commentType;
      if (isResolved !== undefined) params.is_resolved = isResolved;

      const response = await api.get(`/api/v1/comments/document/${documentId}`, { params });
      setComments(response.data);
    } catch (err: any) {
      console.error('Failed to fetch comments:', err);
      setError(err.response?.data?.detail || 'Failed to load comments');
    } finally {
      setLoading(false);
    }
  }, [documentId, commentType, isResolved, onlyRoot]);

  const fetchStats = useCallback(async () => {
    try {
      const response = await api.get(`/api/v1/comments/document/${documentId}/stats`);
      setStats(response.data);
    } catch (err) {
      console.error('Failed to fetch comment stats:', err);
    }
  }, [documentId]);

  const refresh = useCallback(async () => {
    await Promise.all([fetchComments(), fetchStats()]);
  }, [fetchComments, fetchStats]);

  const createComment = useCallback(async (data: CreateCommentData): Promise<Comment | null> => {
    try {
      const response = await api.post('/api/v1/comments', {
        document_id: documentId,
        ...data,
      });

      const newComment = response.data;
      
      // Add to local state
      if (onlyRoot && !data.parent_id) {
        setComments(prev => [newComment, ...prev]);
      } else if (!onlyRoot) {
        setComments(prev => [newComment, ...prev]);
      }

      // Refresh stats
      fetchStats();

      return newComment;
    } catch (err: any) {
      console.error('Failed to create comment:', err);
      setError(err.response?.data?.detail || 'Failed to create comment');
      return null;
    }
  }, [documentId, onlyRoot, fetchStats]);

  const updateComment = useCallback(async (
    id: string,
    data: UpdateCommentData
  ): Promise<Comment | null> => {
    try {
      const response = await api.put(`/api/v1/comments/${id}`, data);
      const updatedComment = response.data;

      // Update local state
      setComments(prev =>
        prev.map(c => (c.id === id ? updatedComment : c))
      );

      return updatedComment;
    } catch (err: any) {
      console.error('Failed to update comment:', err);
      setError(err.response?.data?.detail || 'Failed to update comment');
      return null;
    }
  }, []);

  const deleteComment = useCallback(async (id: string): Promise<boolean> => {
    try {
      await api.delete(`/api/v1/comments/${id}`);

      // Remove from local state
      setComments(prev => prev.filter(c => c.id !== id));
      fetchStats();

      return true;
    } catch (err: any) {
      console.error('Failed to delete comment:', err);
      setError(err.response?.data?.detail || 'Failed to delete comment');
      return false;
    }
  }, [fetchStats]);

  const resolveComment = useCallback(async (
    id: string,
    resolved: boolean
  ): Promise<Comment | null> => {
    try {
      const response = await api.post(`/api/v1/comments/${id}/resolve`, null, {
        params: { resolved },
      });
      const updatedComment = response.data;

      // Update local state
      setComments(prev =>
        prev.map(c => (c.id === id ? updatedComment : c))
      );
      fetchStats();

      return updatedComment;
    } catch (err: any) {
      console.error('Failed to resolve comment:', err);
      setError(err.response?.data?.detail || 'Failed to resolve comment');
      return null;
    }
  }, [fetchStats]);

  const pinComment = useCallback(async (
    id: string,
    pinned: boolean
  ): Promise<Comment | null> => {
    try {
      const response = await api.post(`/api/v1/comments/${id}/pin`, null, {
        params: { pinned },
      });
      const updatedComment = response.data;

      // Update local state
      setComments(prev =>
        prev.map(c => (c.id === id ? updatedComment : c))
      );

      return updatedComment;
    } catch (err: any) {
      console.error('Failed to pin comment:', err);
      setError(err.response?.data?.detail || 'Failed to pin comment');
      return null;
    }
  }, []);

  const addReaction = useCallback(async (
    commentId: string,
    emoji: string
  ): Promise<boolean> => {
    try {
      await api.post(`/api/v1/comments/${commentId}/reactions`, { emoji });

      // Refresh the specific comment to get updated reactions
      const response = await api.get(`/api/v1/comments/${commentId}`);
      const updatedComment = response.data;

      setComments(prev =>
        prev.map(c => (c.id === commentId ? updatedComment : c))
      );

      return true;
    } catch (err: any) {
      console.error('Failed to add reaction:', err);
      return false;
    }
  }, []);

  const removeReaction = useCallback(async (
    commentId: string,
    emoji: string
  ): Promise<boolean> => {
    try {
      await api.delete(`/api/v1/comments/${commentId}/reactions/${encodeURIComponent(emoji)}`);

      // Refresh the specific comment
      const response = await api.get(`/api/v1/comments/${commentId}`);
      const updatedComment = response.data;

      setComments(prev =>
        prev.map(c => (c.id === commentId ? updatedComment : c))
      );

      return true;
    } catch (err: any) {
      console.error('Failed to remove reaction:', err);
      return false;
    }
  }, []);

  const searchComments = useCallback(async (query: string): Promise<Comment[]> => {
    try {
      const response = await api.get(`/api/v1/comments/document/${documentId}/search`, {
        params: { q: query },
      });
      return response.data;
    } catch (err) {
      console.error('Failed to search comments:', err);
      return [];
    }
  }, [documentId]);

  // Initial load
  useEffect(() => {
    refresh();
  }, [documentId, commentType, isResolved, onlyRoot]);

  // Auto-refresh
  useEffect(() => {
    if (!autoRefresh) return;

    const interval = setInterval(() => {
      refresh();
    }, refreshInterval);

    return () => clearInterval(interval);
  }, [autoRefresh, refreshInterval, refresh]);

  // WebSocket real-time updates
  useEffect(() => {
    if (!connected) return;

    const unsubscribeCreated = subscribe('comment:created', (data: any) => {
      if (data.comment.document_id === documentId) {
        refresh();
      }
    });

    const unsubscribeUpdated = subscribe('comment:updated', (data: any) => {
      if (data.comment.document_id === documentId) {
        setComments(prev =>
          prev.map(c => (c.id === data.comment.id ? data.comment : c))
        );
      }
    });

    const unsubscribeDeleted = subscribe('comment:deleted', (data: any) => {
      setComments(prev => prev.filter(c => c.id !== data.comment.id));
      fetchStats();
    });

    const unsubscribeResolved = subscribe('comment:resolved', (data: any) => {
      setComments(prev =>
        prev.map(c => (c.id === data.comment.id ? data.comment : c))
      );
      fetchStats();
    });

    const unsubscribeReaction = subscribe('comment:reaction_added', (data: any) => {
      setComments(prev =>
        prev.map(c => (c.id === data.comment.id ? data.comment : c))
      );
    });

    return () => {
      unsubscribeCreated();
      unsubscribeUpdated();
      unsubscribeDeleted();
      unsubscribeResolved();
      unsubscribeReaction();
    };
  }, [connected, subscribe, documentId, refresh, fetchStats]);

  return {
    comments,
    stats,
    loading,
    error,
    createComment,
    updateComment,
    deleteComment,
    resolveComment,
    pinComment,
    addReaction,
    removeReaction,
    searchComments,
    refresh,
  };
};
