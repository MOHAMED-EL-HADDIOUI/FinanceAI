/**
 * SearchPage Component
 * Redesigned with modern UI/UX using design system components
 */

import React, { useEffect, useState } from 'react';
import { useSearch } from '../../hooks/useSearch';
import { Card, Button } from '../ui';
import SearchBar from './SearchBar';
import FiltersPanel from './FiltersPanel';
import SearchResults from './SearchResults';
import SavedSearches from './SavedSearches';
import styles from './SearchPage.module.css';

export const SearchPage: React.FC = () => {
  const {
    // State
    results,
    total,
    loading,
    error,
    query,
    filters,
    sortBy,
    currentPage,
    pageSize,
    hasMore,
    executionTimeMs,
    suggestions,
    suggestionsLoading,
    savedSearches,
    savedSearchesLoading,
    
    // Operations
    searchDebounced,
    updateFilters,
    clearFilters,
    updateSortBy,
    goToPage,
    getSuggestionsDebounced,
    trackClick,
    loadSavedSearches,
    createSavedSearch,
    executeSavedSearch,
    deleteSavedSearch,
    updateSavedSearch,
  } = useSearch();
  
  const [showFilters, setShowFilters] = useState(true);
  const [showSavedSearches, setShowSavedSearches] = useState(false);
  const [saveDialogOpen, setSaveDialogOpen] = useState(false);
  const [saveName, setSaveName] = useState('');
  const [saveDescription, setSaveDescription] = useState('');
  const [savePublic, setSavePublic] = useState(false);
  
  // Load saved searches on mount
  useEffect(() => {
    loadSavedSearches();
  }, [loadSavedSearches]);
  
  // Handle query change
  const handleQueryChange = (value: string) => {
    searchDebounced(value);
    if (value.length >= 2) {
      getSuggestionsDebounced(value);
    }
  };
  
  // Handle search submit
  const handleSearch = (value: string) => {
    searchDebounced(value, undefined, 0); // Execute immediately
  };
  
  // Handle result click
  const handleResultClick = (result: any, position: number) => {
    trackClick(result.id, position);
    window.location.href = `/documents/${result.id}`;
  };
  
  // Handle save search
  const handleSaveSearch = async () => {
    if (!saveName.trim()) {
      alert('Please enter a name for this search');
      return;
    }
    
    try {
      await createSavedSearch(saveName, saveDescription, savePublic);
      setSaveDialogOpen(false);
      setSaveName('');
      setSaveDescription('');
      setSavePublic(false);
      alert('Search saved successfully!');
    } catch (error: any) {
      alert(error.message || 'Failed to save search');
    }
  };
  
  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>Search</h1>
          <p className={styles.subtitle}>
            Find documents, comments, and insights across your workspace
          </p>
        </div>
        
        <div className={styles.headerActions}>
          <Button
            variant={showFilters ? 'primary' : 'ghost'}
            size="md"
            onClick={() => setShowFilters(!showFilters)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
              <path
                d="M4 6h12M6 10h8M8 14h4"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
            Filters
          </Button>
          
          <Button
            variant={showSavedSearches ? 'primary' : 'ghost'}
            size="md"
            onClick={() => setShowSavedSearches(!showSavedSearches)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
              <path
                d="M5 3h10a2 2 0 0 1 2 2v14l-7-3-7 3V5a2 2 0 0 1 2-2z"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
              />
            </svg>
            Saved
          </Button>
          
          {query && (
            <Button
              variant="secondary"
              size="md"
              onClick={() => setSaveDialogOpen(true)}
            >
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M10 5v10M5 10h10"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
              </svg>
              Save Search
            </Button>
          )}
        </div>
      </div>
      
      {/* Search Bar */}
      <div className={styles.searchBarSection}>
        <SearchBar
          value={query}
          onChange={handleQueryChange}
          onSearch={handleSearch}
          suggestions={suggestions}
          suggestionsLoading={suggestionsLoading}
          autoFocus
        />
      </div>
      
      {/* Main Content */}
      <div className={styles.content}>
        {/* Left Sidebar - Filters */}
        {showFilters && (
          <aside className={styles.sidebar}>
            <Card variant="outlined" className={styles.filtersCard}>
              <Card.Header>
                <Card.Title>Filters</Card.Title>
              </Card.Header>
              <Card.Content>
                <FiltersPanel
                  filters={filters}
                  onChange={updateFilters}
                  onClear={clearFilters}
                />
              </Card.Content>
            </Card>
          </aside>
        )}
        
        {/* Center - Results */}
        <main className={styles.main}>
          <SearchResults
            results={results}
            total={total}
            loading={loading}
            error={error}
            query={query}
            sortBy={sortBy}
            onSortChange={updateSortBy}
            currentPage={currentPage}
            pageSize={pageSize}
            hasMore={hasMore}
            onPageChange={goToPage}
            onResultClick={handleResultClick}
            executionTimeMs={executionTimeMs}
          />
        </main>
        
        {/* Right Sidebar - Saved Searches */}
        {showSavedSearches && (
          <aside className={styles.sidebar}>
            <Card variant="outlined" className={styles.savedCard}>
              <Card.Header>
                <Card.Title>Saved Searches</Card.Title>
              </Card.Header>
              <Card.Content>
                <SavedSearches
                  savedSearches={savedSearches}
                  loading={savedSearchesLoading}
                  onExecute={executeSavedSearch}
                  onDelete={deleteSavedSearch}
                  onUpdate={updateSavedSearch}
                />
              </Card.Content>
            </Card>
          </aside>
        )}
      </div>
      
      {/* Save Search Dialog */}
      {saveDialogOpen && (
        <div className={styles.modalOverlay} onClick={() => setSaveDialogOpen(false)}>
          <Card 
            variant="elevated" 
            className={styles.modalContent} 
            onClick={e => e.stopPropagation()}
          >
            <Card.Header>
              <Card.Title>Save Search</Card.Title>
              <button
                type="button"
                className={styles.modalClose}
                onClick={() => setSaveDialogOpen(false)}
                aria-label="Close"
              >
                ×
              </button>
            </Card.Header>
            
            <Card.Content>
              <div className={styles.formGroup}>
                <label className={styles.label}>Name *</label>
                <input
                  type="text"
                  className={styles.input}
                  value={saveName}
                  onChange={e => setSaveName(e.target.value)}
                  placeholder="e.g., Q4 Contracts"
                  autoFocus
                />
              </div>
              
              <div className={styles.formGroup}>
                <label className={styles.label}>Description</label>
                <textarea
                  className={styles.textarea}
                  value={saveDescription}
                  onChange={e => setSaveDescription(e.target.value)}
                  placeholder="Optional description..."
                  rows={3}
                />
              </div>
              
              <div className={styles.formGroup}>
                <label className={styles.checkboxLabel}>
                  <input
                    type="checkbox"
                    className={styles.checkbox}
                    checked={savePublic}
                    onChange={e => setSavePublic(e.target.checked)}
                  />
                  <span>Make this search public</span>
                </label>
              </div>
              
              <div className={styles.searchPreview}>
                <strong>Query:</strong> {query}
              </div>
            </Card.Content>
            
            <Card.Footer className={styles.modalFooter}>
              <Button
                variant="ghost"
                size="lg"
                onClick={() => setSaveDialogOpen(false)}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="lg"
                onClick={handleSaveSearch}
              >
                Save
              </Button>
            </Card.Footer>
          </Card>
        </div>
      )}
    </div>
  );
};

export default SearchPage;
