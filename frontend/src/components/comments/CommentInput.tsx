import React, { useState, useRef } from 'react';
import { useMentionAutocomplete, MentionUser } from '../../hooks/useMentions';

interface CommentInputProps {
  onSubmit: (content: string, type: string) => void;
  onCancel?: () => void;
  initialContent?: string;
  initialType?: string;
  placeholder?: string;
  autoFocus?: boolean;
}

export const CommentInput: React.FC<CommentInputProps> = ({
  onSubmit,
  onCancel,
  initialContent = '',
  initialType = 'regular',
  placeholder = 'Write a comment...',
  autoFocus = false,
}) => {
  const [content, setContent] = useState(initialContent);
  const [commentType, setCommentType] = useState(initialType);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const {
    showAutocomplete,
    suggestions,
    selectedIndex,
    handleTextChange,
    handleKeyDown,
    selectSuggestion,
  } = useMentionAutocomplete({
    onMentionSelect: (user: MentionUser) => {
      if (!textareaRef.current) return;
      const cursorPos = textareaRef.current.selectionStart;
      const before = content.slice(0, cursorPos).replace(/@[a-zA-Z0-9_-]*$/, '');
      const after = content.slice(cursorPos);
      const newContent = before + user.mention_text + ' ' + after;
      setContent(newContent);
      setTimeout(() => {
        textareaRef.current?.focus();
        const newPos = before.length + user.mention_text.length + 1;
        textareaRef.current?.setSelectionRange(newPos, newPos);
      }, 0);
    },
  });

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newContent = e.target.value;
    setContent(newContent);
    handleTextChange(newContent, e.target.selectionStart);
  };

  const handleSubmit = () => {
    if (!content.trim()) return;
    onSubmit(content, commentType);
    setContent('');
    setCommentType('regular');
  };

  return (
    <div className="space-y-2 relative">
      <textarea
        ref={textareaRef}
        value={content}
        onChange={handleChange}
        onKeyDown={(e) => {
          if (handleKeyDown(e)) return;
          if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
            e.preventDefault();
            handleSubmit();
          }
        }}
        placeholder={placeholder}
        autoFocus={autoFocus}
        rows={3}
        className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100"
      />

      {/* Mention Autocomplete */}
      {showAutocomplete && suggestions.length > 0 && (
        <div className="absolute z-10 w-64 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg shadow-lg max-h-48 overflow-y-auto">
          {suggestions.map((user, index) => (
            <button
              key={user.id}
              onClick={() => selectSuggestion(user)}
              className={`w-full px-3 py-2 text-left hover:bg-gray-100 dark:hover:bg-gray-700 ${
                index === selectedIndex ? 'bg-blue-50 dark:bg-blue-900/20' : ''
              }`}
            >
              <div className="font-medium text-sm text-gray-900 dark:text-gray-100">
                {user.full_name || user.email}
              </div>
              <div className="text-xs text-gray-500 dark:text-gray-400">
                {user.mention_text}
              </div>
            </button>
          ))}
        </div>
      )}

      <div className="flex items-center justify-between">
        <select
          value={commentType}
          onChange={(e) => setCommentType(e.target.value)}
          className="px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100"
        >
          <option value="regular">💬 Comment</option>
          <option value="suggestion">💡 Suggestion</option>
          <option value="question">❓ Question</option>
          <option value="issue">⚠️ Issue</option>
        </select>

        <div className="flex gap-2">
          {onCancel && (
            <button
              onClick={onCancel}
              className="px-4 py-1.5 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition-colors"
            >
              Cancel
            </button>
          )}
          <button
            onClick={handleSubmit}
            disabled={!content.trim()}
            className="px-4 py-1.5 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg transition-colors"
          >
            Post
          </button>
        </div>
      </div>
    </div>
  );
};
