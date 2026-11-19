import React, { useState } from 'react';
import { Comment } from '../../hooks/useComments';
import { CommentInput } from './CommentInput';

interface CommentItemProps {
  comment: Comment;
  onUpdate: (id: string, data: any) => Promise<any>;
  onDelete: (id: string) => Promise<boolean>;
  onResolve: (id: string, resolved: boolean) => Promise<any>;
  onPin: (id: string, pinned: boolean) => Promise<any>;
  onReaction: (commentId: string, emoji: string) => Promise<boolean>;
  onRemoveReaction: (commentId: string, emoji: string) => Promise<boolean>;
  onReply: (data: any) => Promise<any>;
}

export const CommentItem: React.FC<CommentItemProps> = ({
  comment,
  onUpdate,
  onDelete,
  onResolve,
  onPin,
  onReaction,
  onRemoveReaction,
  onReply,
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [showReplyInput, setShowReplyInput] = useState(false);
  const [showReactions, setShowReactions] = useState(false);

  const quickReactions = ['👍', '❤️', '🎉', '👏', '🔥'];

  const handleEdit = async (content: string, type: string) => {
    await onUpdate(comment.id, { content, comment_type: type });
    setIsEditing(false);
  };

  const handleReply = async (content: string, type: string) => {
    await onReply({ content, comment_type: type, parent_id: comment.id });
    setShowReplyInput(false);
  };

  return (
    <div className="p-4 hover:bg-gray-50 dark:hover:bg-gray-800/50">
      <div className="flex gap-3">
        <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white font-medium text-sm">
          {comment.author?.full_name?.[0] || comment.author?.email[0]}
        </div>
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="font-medium text-sm text-gray-900 dark:text-gray-100">
              {comment.author?.full_name || comment.author?.email}
            </span>
            <span className="text-xs text-gray-500">{new Date(comment.created_at).toLocaleString()}</span>
            {comment.is_pinned && <span className="text-xs">📌</span>}
            {comment.is_resolved && <span className="text-xs">✅</span>}
          </div>

          {isEditing ? (
            <CommentInput
              initialContent={comment.content}
              initialType={comment.comment_type}
              onSubmit={handleEdit}
              onCancel={() => setIsEditing(false)}
            />
          ) : (
            <>
              <p className="text-sm text-gray-900 dark:text-gray-100 whitespace-pre-wrap">{comment.content}</p>
              
              {/* Reactions */}
              {comment.reactions && comment.reactions.length > 0 && (
                <div className="flex gap-2 mt-2">
                  {comment.reactions.map(r => (
                    <button
                      key={r.emoji}
                      onClick={() => onRemoveReaction(comment.id, r.emoji)}
                      className="px-2 py-1 text-sm bg-gray-100 dark:bg-gray-800 rounded-full hover:bg-gray-200 dark:hover:bg-gray-700"
                    >
                      {r.emoji} {r.count}
                    </button>
                  ))}
                </div>
              )}

              {/* Actions */}
              <div className="flex gap-3 mt-2">
                <button onClick={() => setShowReplyInput(!showReplyInput)} className="text-xs text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200">Reply</button>
                <button onClick={() => setIsEditing(true)} className="text-xs text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200">Edit</button>
                <button onClick={() => onResolve(comment.id, !comment.is_resolved)} className="text-xs text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200">{comment.is_resolved ? 'Unresolve' : 'Resolve'}</button>
                <button onClick={() => onPin(comment.id, !comment.is_pinned)} className="text-xs text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200">Pin</button>
                <button onClick={() => onDelete(comment.id)} className="text-xs text-red-600 dark:text-red-400 hover:text-red-900 dark:hover:text-red-200">Delete</button>
                <div className="relative">
                  <button onClick={() => setShowReactions(!showReactions)} className="text-xs text-gray-600 dark:text-gray-400">React</button>
                  {showReactions && (
                    <div className="absolute z-10 flex gap-1 p-2 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg">
                      {quickReactions.map(emoji => (
                        <button key={emoji} onClick={() => { onReaction(comment.id, emoji); setShowReactions(false); }} className="text-lg hover:scale-125 transition-transform">{emoji}</button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}

          {/* Reply Input */}
          {showReplyInput && (
            <div className="mt-3">
              <CommentInput onSubmit={handleReply} onCancel={() => setShowReplyInput(false)} placeholder="Write a reply..." />
            </div>
          )}

          {/* Replies */}
          {comment.replies && comment.replies.length > 0 && (
            <div className="mt-3 pl-4 border-l-2 border-gray-200 dark:border-gray-700 space-y-3">
              {comment.replies.map(reply => (
                <CommentItem key={reply.id} comment={reply} onUpdate={onUpdate} onDelete={onDelete} onResolve={onResolve} onPin={onPin} onReaction={onReaction} onRemoveReaction={onRemoveReaction} onReply={onReply} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
