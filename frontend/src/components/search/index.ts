/**
 * Search Components - Barrel Export
 * Phase 2B Week 4: Advanced Search & Filtering
 */

export { default as SearchPage } from './SearchPage';
export { default as SearchBar } from './SearchBar';
export { default as FiltersPanel } from './FiltersPanel';
export { default as SearchResults } from './SearchResults';
export { default as SavedSearches } from './SavedSearches';

// Re-export hook for convenience
export { useSearch } from '../../hooks/useSearch';

// Type exports
export type {
  SearchFilters,
  SearchResult,
  SearchResponse,
  SavedSearch,
  SearchSuggestion
} from '../../hooks/useSearch';
