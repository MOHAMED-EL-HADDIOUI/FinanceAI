/**
 * MentionAutocomplete Component - Phase 2B Week 5
 * @mention user autocomplete dropdown
 */
import React, { useState, useEffect, useRef } from 'react';
import './MentionAutocomplete.css';

interface User {
  id: string;
  email: string;
  display_name: string;
}

interface MentionAutocompleteProps {
  onSelect: (user: User) => void;
  query: string;
  position: { top: number; left: number };
}

export const MentionAutocomplete: React.FC<MentionAutocompleteProps> = ({
  onSelect,
  query,
  position
}) => {
  const [users, setUsers] = useState<User[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  
  // Fetch users on query change
  useEffect(() => {
    if (!query) {
      setUsers([]);
      return;
    }
    
    fetchUsers(query);
  }, [query]);
  
  const fetchUsers = async (q: string) => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`/api/notifications/mentions/users?query=${encodeURIComponent(q)}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      setUsers(data.users);
      setSelectedIndex(0);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (users.length === 0) return;
      
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIndex(i => Math.min(i + 1, users.length - 1));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIndex(i => Math.max(i - 1, 0));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (users[selectedIndex]) {
          onSelect(users[selectedIndex]);
        }
      } else if (e.key === 'Escape') {
        e.preventDefault();
        setUsers([]);
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [users, selectedIndex, onSelect]);
  
  // Scroll selected item into view
  useEffect(() => {
    const selectedElement = dropdownRef.current?.querySelector('.mention-item.selected');
    selectedElement?.scrollIntoView({ block: 'nearest' });
  }, [selectedIndex]);
  
  if (users.length === 0) return null;
  
  return (
    <div
      ref={dropdownRef}
      className="mention-autocomplete"
      style={{ top: position.top, left: position.left }}
    >
      {isLoading ? (
        <div className="mention-loading">Loading...</div>
      ) : (
        users.map((user, index) => (
          <div
            key={user.id}
            className={`mention-item ${index === selectedIndex ? 'selected' : ''}`}
            onClick={() => onSelect(user)}
          >
            <div className="mention-avatar">{user.display_name[0].toUpperCase()}</div>
            <div className="mention-info">
              <div className="mention-name">@{user.display_name}</div>
              <div className="mention-email">{user.email}</div>
            </div>
          </div>
        ))
      )}
    </div>
  );
};
