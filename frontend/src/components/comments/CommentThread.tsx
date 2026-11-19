import React, { useState } from 'react';
import { useComments, Comment } from '../../hooks/useComments';
import { CommentItem } from './CommentItem';
import { CommentInput } from './CommentInput';

interface CommentThreadProps {
  documentId: string;
  commentType?: 'regular' | 'suggestion' | 'question' | 'issue';
  showResolved?: boolean;
  className?: string;
}

export const CommentThread: React.FC<CommentThreadProps> = ({
  documentId,
  commentType,
  showResolved = false,
  className = '',
}) => {
  const {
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
  } = useComments({
    documentId,
    commentType,
    isResolved: showResolved ? undefined : false,
    onlyRoot: true,
  });

  const [filterType, setFilterType] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'pinned'>('newest');
  const [showInput, setShowInput] = useState(false);

  const filteredComments = React.useMemo(() => {
    let filtered = [...comments];

    // Filter by type
    if (filterType !== 'all') {
      filtered = filtered.filter(c => c.comment_type === filterType);
    }

    // Sort
    switch (sortBy) {
      case 'pinned':
        filtered.sort((a, b) => {
          if (a.is_pinned && !b.is_pinned) return -1;
          if (!a.is_pinned && b.is_pinned) return 1;
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        });
        break;
      case 'oldest':
        filtered.sort((a, b) =>
          new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
        );
        break;
      case 'newest':
      default:
        filtered.sort((a, b) =>
          new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        );
        break;
    }

    return filtered;
  }, [comments, filterType, sortBy]);

  const handleCreateComment = async (content: string, commentType: string) => {
    const comment = await createComment({ content, comment_type: commentType as any });
    if (comment) {
      setShowInput(false);
    }
  };

  if (error) {
    return (
      <div className={`p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg ${className}`}>
        <p className="text-sm text-red-800 dark:text-red-200">{error}</p>
      </div>
    );
  }

  return (
    <div className={`flex flex-col h-full bg-white dark:bg-gray-900 ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center gap-4">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
            Comments {stats && `(${stats.total_comments})`}
          </h2>
          {stats && stats.unresolved > 0 && (
            <span className="px-2 py-1 text-xs font-medium bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 rounded-full">
              {stats.unresolved} unresolved
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {/* Filter */}
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100"
          >
            <option value="all">All types</option>
            <option value="regular">Regular</option>
            <option value="suggestion">Suggestions</option>
            <option value="question">Questions</option>
            <option value="issue">Issues</option>
          </select>

          {/* Sort */}
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100"
          >
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
            <option value="pinned">Pinned first</option>
          </select>

          <button
            onClick={() => setShowInput(!showInput)}
            className="px-4 py-1.5 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors"
          >
            + Add Comment
          </button>
        </div>
      </div>

      {/* New Comment Input */}
      {showInput && (
        <div className="p-4 border-b border-gray-200 dark:border-gray-700">
          <CommentInput
            onSubmit={handleCreateComment}
            onCancel={() => setShowInput(false)}
            placeholder="Add a comment..."
          />
        </div>
      )}

      {/* Comments List */}
      <div className="flex-1 overflow-y-auto">
        {loading && comments.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="w-8 h-8 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin" />
          </div>
        ) : filteredComments.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full p-8 text-center">
            <div className="text-4xl mb-2">💬</div>
            <p className="text-gray-500 dark:text-gray-400">No comments yet</p>
            <p className="text-sm text-gray-400 dark:text-gray-500 mt-1">
              Be the first to add a comment
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200 dark:divide-gray-700">
            {filteredComments.map((comment) => (
              <CommentItem
                key={comment.id}
                comment={comment}
                onUpdate={updateComment}
                onDelete={deleteComment}
                onResolve={resolveComment}
                onPin={pinComment}
                onReaction={addReaction}
                onRemoveReaction={removeReaction}
                onReply={createComment}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
