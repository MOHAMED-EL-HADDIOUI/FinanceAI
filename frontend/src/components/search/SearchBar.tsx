/**
 * SearchBar Component
 * Phase 2B Week 4: Advanced Search & Filtering
 * 
 * Search input with:
 * - Real-time search with debouncing
 * - Autocomplete suggestions
 * - Query syntax highlighting
 * - Recent searches
 * - Clear button
 */

import React, { useState, useRef, useEffect } from 'react';
import './SearchBar.css';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  onSearch: (value: string) => void;
  suggestions?: string[];
  suggestionsLoading?: boolean;
  placeholder?: string;
  autoFocus?: boolean;
  disabled?: boolean;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  value,
  onChange,
  onSearch,
  suggestions = [],
  suggestionsLoading = false,
  placeholder = 'Search documents, comments, insights...',
  autoFocus = false,
  disabled = false,
}) => {
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [selectedSuggestionIndex, setSelectedSuggestionIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const suggestionsRef = useRef<HTMLDivElement>(null);
  
  // Focus input on mount if autoFocus
  useEffect(() => {
    if (autoFocus && inputRef.current) {
      inputRef.current.focus();
    }
  }, [autoFocus]);
  
  // Close suggestions when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        suggestionsRef.current &&
        !suggestionsRef.current.contains(event.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(event.target as Node)
      ) {
        setShowSuggestions(false);
      }
    };
    
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);
  
  // Handle input change
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value;
    onChange(newValue);
    setShowSuggestions(newValue.length >= 2);
    setSelectedSuggestionIndex(-1);
  };
  
  // Handle input focus
  const handleInputFocus = () => {
    if (value.length >= 2 && suggestions.length > 0) {
      setShowSuggestions(true);
    }
  };
  
  // Handle key down
  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!showSuggestions || suggestions.length === 0) {
      if (e.key === 'Enter') {
        onSearch(value);
      }
      return;
    }
    
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setSelectedSuggestionIndex(prev =>
          prev < suggestions.length - 1 ? prev + 1 : prev
        );
        break;
      
      case 'ArrowUp':
        e.preventDefault();
        setSelectedSuggestionIndex(prev => (prev > 0 ? prev - 1 : -1));
        break;
      
      case 'Enter':
        e.preventDefault();
        if (selectedSuggestionIndex >= 0) {
          const selectedSuggestion = suggestions[selectedSuggestionIndex];
          onChange(selectedSuggestion);
          onSearch(selectedSuggestion);
        } else {
          onSearch(value);
        }
        setShowSuggestions(false);
        setSelectedSuggestionIndex(-1);
        break;
      
      case 'Escape':
        setShowSuggestions(false);
        setSelectedSuggestionIndex(-1);
        break;
    }
  };
  
  // Handle suggestion click
  const handleSuggestionClick = (suggestion: string) => {
    onChange(suggestion);
    onSearch(suggestion);
    setShowSuggestions(false);
    setSelectedSuggestionIndex(-1);
    inputRef.current?.focus();
  };
  
  // Handle clear button
  const handleClear = () => {
    onChange('');
    setShowSuggestions(false);
    setSelectedSuggestionIndex(-1);
    inputRef.current?.focus();
  };
  
  // Handle search button
  const handleSearchClick = () => {
    onSearch(value);
    setShowSuggestions(false);
  };
  
  // Highlight query syntax
  const highlightSyntax = (text: string) => {
    // Simple syntax highlighting for boolean operators
    const parts = text.split(/\b(AND|OR|NOT)\b/g);
    return parts.map((part, index) => {
      if (['AND', 'OR', 'NOT'].includes(part)) {
        return (
          <span key={index} className="syntax-operator">
            {part}
          </span>
        );
      }
      return <span key={index}>{part}</span>;
    });
  };
  
  return (
    <div className="search-bar-container">
      <div className="search-bar">
        {/* Search icon */}
        <div className="search-icon">
          <svg
            width="20"
            height="20"
            viewBox="0 0 20 20"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M9 17A8 8 0 1 0 9 1a8 8 0 0 0 0 16zM19 19l-4.35-4.35"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        
        {/* Input field */}
        <input
          ref={inputRef}
          type="text"
          className="search-input"
          value={value}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          onFocus={handleInputFocus}
          placeholder={placeholder}
          disabled={disabled}
          autoComplete="off"
          spellCheck="false"
        />
        
        {/* Clear button */}
        {value && !disabled && (
          <button
            type="button"
            className="search-clear-btn"
            onClick={handleClear}
            aria-label="Clear search"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                d="M12 4L4 12M4 4l8 8"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
          </button>
        )}
        
        {/* Search button */}
        <button
          type="button"
          className="search-btn"
          onClick={handleSearchClick}
          disabled={disabled || !value.trim()}
          aria-label="Search"
        >
          Search
        </button>
      </div>
      
      {/* Suggestions dropdown */}
      {showSuggestions && (suggestions.length > 0 || suggestionsLoading) && (
        <div ref={suggestionsRef} className="search-suggestions">
          {suggestionsLoading ? (
            <div className="suggestion-loading">
              <div className="loading-spinner-small" />
              <span>Loading suggestions...</span>
            </div>
          ) : (
            <ul className="suggestions-list">
              {suggestions.map((suggestion, index) => (
                <li
                  key={index}
                  className={`suggestion-item ${
                    index === selectedSuggestionIndex ? 'selected' : ''
                  }`}
                  onClick={() => handleSuggestionClick(suggestion)}
                  onMouseEnter={() => setSelectedSuggestionIndex(index)}
                >
                  <div className="suggestion-icon">
                    <svg
                      width="16"
                      height="16"
                      viewBox="0 0 16 16"
                      fill="none"
                      xmlns="http://www.w3.org/2000/svg"
                    >
                      <path
                        d="M7 13A6 6 0 1 0 7 1a6 6 0 0 0 0 12zM15 15l-3.35-3.35"
                        stroke="currentColor"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                      />
                    </svg>
                  </div>
                  <div className="suggestion-text">
                    {highlightSyntax(suggestion)}
                  </div>
                  <div className="suggestion-action">
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 14 14"
                      fill="none"
                      xmlns="http://www.w3.org/2000/svg"
                    >
                      <path
                        d="M1 7h12M7 1l6 6-6 6"
                        stroke="currentColor"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </div>
                </li>
              ))}
            </ul>
          )}
          
          {/* Syntax help footer */}
          <div className="suggestions-footer">
            <div className="syntax-help">
              <span className="syntax-tip">
                <strong>Tip:</strong> Use AND, OR, NOT for boolean search, "quotes" for phrases
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SearchBar;
