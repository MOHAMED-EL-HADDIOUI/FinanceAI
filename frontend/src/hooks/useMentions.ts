import React, { useState, useCallback, useMemo } from 'react';
import { api } from '../lib/api';

export interface MentionUser {
  id: string;
  email: string;
  full_name?: string;
  mention_text: string;
}

interface UseMentionsReturn {
  searchUsers: (query: string) => Promise<MentionUser[]>;
  parseMentions: (text: string) => string[];
  highlightMentions: (text: string) => React.ReactNode;
  insertMention: (text: string, cursorPosition: number, user: MentionUser) => {
    newText: string;
    newCursorPosition: number;
  };
}

export const useMentions = (): UseMentionsReturn => {
  const [mentionCache, setMentionCache] = useState<Map<string, MentionUser[]>>(new Map());

  const searchUsers = useCallback(async (query: string): Promise<MentionUser[]> => {
    if (!query || query.length < 2) return [];

    // Check cache
    if (mentionCache.has(query)) {
      return mentionCache.get(query)!;
    }

    try {
      const response = await api.get('/api/v1/notifications/search-users', {
        params: { q: query, limit: 10 },
      });

      const users = response.data;

      // Update cache
      setMentionCache(prev => new Map(prev).set(query, users));

      return users;
    } catch (err) {
      console.error('Failed to search users:', err);
      return [];
    }
  }, [mentionCache]);

  const parseMentions = useCallback((text: string): string[] => {
    // Extract all @mentions from text
    const mentionPattern = /@([a-zA-Z0-9_-]+)/g;
    const matches = text.match(mentionPattern);

    if (!matches) return [];

    // Remove @ prefix and return unique mentions
    return [...new Set(matches.map(m => m.slice(1)))];
  }, []);

  const highlightMentions = useCallback((text: string): React.ReactNode => {
    // This would typically be used with a rich text editor
    // For now, return the text as-is
    // In a real implementation, you'd wrap mentions in styled spans
    const parts = text.split(/(@[a-zA-Z0-9_-]+)/g);

    return parts.map((part, index) => {
      if (part.startsWith('@')) {
        return React.createElement(
          'span',
          {
            key: index,
            className: 'text-blue-600 dark:text-blue-400 font-medium hover:underline cursor-pointer',
          },
          part
        );
      }
      return part;
    });
  }, []);

  const insertMention = useCallback((
    text: string,
    cursorPosition: number,
    user: MentionUser
  ): { newText: string; newCursorPosition: number } => {
    // Find the @ symbol before cursor
    let atPosition = cursorPosition - 1;
    while (atPosition >= 0 && text[atPosition] !== '@') {
      atPosition--;
    }

    if (atPosition < 0 || text[atPosition] !== '@') {
      // No @ found, insert mention at cursor
      const before = text.slice(0, cursorPosition);
      const after = text.slice(cursorPosition);
      const mentionText = `@${user.mention_text} `;
      const newText = before + mentionText + after;
      const newCursorPosition = cursorPosition + mentionText.length;

      return { newText, newCursorPosition };
    }

    // Replace from @ to cursor with mention
    const before = text.slice(0, atPosition);
    const after = text.slice(cursorPosition);
    const mentionText = `@${user.mention_text} `;
    const newText = before + mentionText + after;
    const newCursorPosition = atPosition + mentionText.length;

    return { newText, newCursorPosition };
  }, []);

  return {
    searchUsers,
    parseMentions,
    highlightMentions,
    insertMention,
  };
};

// Hook for mention autocomplete in a text input
interface UseMentionAutocompleteOptions {
  onMentionSelect?: (user: MentionUser) => void;
}

interface UseMentionAutocompleteReturn {
  showAutocomplete: boolean;
  mentionQuery: string;
  suggestions: MentionUser[];
  selectedIndex: number;
  handleTextChange: (text: string, cursorPosition: number) => void;
  handleKeyDown: (e: React.KeyboardEvent) => boolean;
  selectSuggestion: (user: MentionUser) => void;
  closeAutocomplete: () => void;
}

export const useMentionAutocomplete = (
  options: UseMentionAutocompleteOptions = {}
): UseMentionAutocompleteReturn => {
  const { onMentionSelect } = options;
  const { searchUsers } = useMentions();

  const [showAutocomplete, setShowAutocomplete] = useState(false);
  const [mentionQuery, setMentionQuery] = useState('');
  const [suggestions, setSuggestions] = useState<MentionUser[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);

  const handleTextChange = useCallback(async (text: string, cursorPosition: number) => {
    // Check if cursor is after an @
    let atPosition = cursorPosition - 1;
    while (atPosition >= 0 && text[atPosition] !== ' ' && text[atPosition] !== '\n') {
      atPosition--;
    }
    atPosition++; // Move to first char after space/newline

    if (text[atPosition] === '@') {
      // Extract query after @
      const query = text.slice(atPosition + 1, cursorPosition);

      // Check if query contains spaces (mention complete)
      if (query.includes(' ') || query.includes('\n')) {
        setShowAutocomplete(false);
        return;
      }

      setMentionQuery(query);

      if (query.length >= 2) {
        const users = await searchUsers(query);
        setSuggestions(users);
        setSelectedIndex(0);
        setShowAutocomplete(users.length > 0);
      } else if (query.length === 0) {
        // Just typed @
        setShowAutocomplete(true);
        setSuggestions([]);
      } else {
        setShowAutocomplete(false);
      }
    } else {
      setShowAutocomplete(false);
    }
  }, [searchUsers]);

  const handleKeyDown = useCallback((e: React.KeyboardEvent): boolean => {
    if (!showAutocomplete || suggestions.length === 0) return false;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => (prev + 1) % suggestions.length);
      return true;
    }

    if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => (prev - 1 + suggestions.length) % suggestions.length);
      return true;
    }

    if (e.key === 'Enter' || e.key === 'Tab') {
      e.preventDefault();
      if (suggestions[selectedIndex]) {
        selectSuggestion(suggestions[selectedIndex]);
      }
      return true;
    }

    if (e.key === 'Escape') {
      e.preventDefault();
      closeAutocomplete();
      return true;
    }

    return false;
  }, [showAutocomplete, suggestions, selectedIndex]);

  const selectSuggestion = useCallback((user: MentionUser) => {
    onMentionSelect?.(user);
    setShowAutocomplete(false);
    setSuggestions([]);
    setMentionQuery('');
  }, [onMentionSelect]);

  const closeAutocomplete = useCallback(() => {
    setShowAutocomplete(false);
    setSuggestions([]);
    setMentionQuery('');
    setSelectedIndex(0);
  }, []);

  return {
    showAutocomplete,
    mentionQuery,
    suggestions,
    selectedIndex,
    handleTextChange,
    handleKeyDown,
    selectSuggestion,
    closeAutocomplete,
  };
};
