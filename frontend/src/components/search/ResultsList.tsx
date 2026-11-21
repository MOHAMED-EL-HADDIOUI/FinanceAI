import React from 'react';
import { FileText, Calendar, Globe, Star, ExternalLink } from 'lucide-react';
import type { SearchResult } from '../../hooks/useSearch';
import { SafeHighlight } from './SafeHighlight';

interface ResultsListProps {
  results: SearchResult[];
  onResultClick: (result: SearchResult) => void;
  loading?: boolean;
}

export const ResultsList: React.FC<ResultsListProps> = ({
  results,
  onResultClick,
  loading = false,
}) => {
  if (loading) {
    return (
      <div className="space-y-4">
        {[...Array(5)].map((_, i) => (
          <div
            key={i}
            className="bg-white dark:bg-gray-800 rounded-lg p-6 border border-gray-200 dark:border-gray-700 animate-pulse"
          >
            <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-3"></div>
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-full mb-2"></div>
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-5/6"></div>
          </div>
        ))}
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-lg p-12 border border-gray-200 dark:border-gray-700 text-center">
        <FileText className="h-16 w-16 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          No results found
        </h3>
        <p className="text-gray-600 dark:text-gray-400">
          Try adjusting your search query or filters
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {results.map(result => (
        <article
          key={result.id}
          onClick={() => onResultClick(result)}
          className="bg-white dark:bg-gray-800 rounded-lg p-6 border border-gray-200 dark:border-gray-700 hover:border-blue-500 dark:hover:border-blue-500 transition-colors cursor-pointer group"
        >
          {/* Header */}
          <div className="flex items-start justify-between mb-3">
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400 mb-1">
                {result.title}
              </h3>
              <div className="flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400">
                <span className="flex items-center gap-1">
                  <FileText className="h-4 w-4" />
                  {result.category}
                </span>
                <span className="flex items-center gap-1">
                  <Globe className="h-4 w-4" />
                  {(result.language || 'en').toUpperCase()}
                </span>
                <span className="flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  {new Date(result.created_at).toLocaleDateString()}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <div className="flex items-center gap-1 px-2 py-1 bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 rounded-full text-sm font-medium">
                <Star className="h-3 w-3" />
                {(result.relevance_score * 100).toFixed(0)}%
              </div>
              <ExternalLink className="h-5 w-5 text-gray-400 opacity-0 group-hover:opacity-100 transition-opacity" />
            </div>
          </div>

          {/* Content Preview */}
          <p className="text-gray-700 dark:text-gray-300 mb-3 line-clamp-3">
            {result.content_preview}
          </p>

          {/* Highlights */}
          {result.highlights && result.highlights.length > 0 && (
            <div className="mt-3 space-y-1">
              {result.highlights.map((highlight, index) => (
                <div
                  key={index}
                  className="text-sm text-gray-600 dark:text-gray-400 bg-yellow-50 dark:bg-yellow-900/20 px-3 py-2 rounded"
                >
                  <SafeHighlight text={highlight} />
                </div>
              ))}
            </div>
          )}

          {/* Footer */}
          {result.matched_chunks && result.matched_chunks > 0 && (
            <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
              <span className="text-sm text-gray-600 dark:text-gray-400">
                {result.matched_chunks} matching {result.matched_chunks === 1 ? 'section' : 'sections'}
              </span>
            </div>
          )}
        </article>
      ))}
    </div>
  );
};
