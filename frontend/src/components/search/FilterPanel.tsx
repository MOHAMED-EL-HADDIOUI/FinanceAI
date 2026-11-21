import React, { useState } from 'react';
import { Filter, X, ChevronDown, ChevronUp } from 'lucide-react';
import type { SearchFilters } from '../../hooks/useSearch';

interface FilterPanelProps {
  filters: SearchFilters;
  onFiltersChange: (filters: SearchFilters) => void;
  onClear: () => void;
}

const CATEGORIES = [
  'Trésorerie générale',
  'Dépenses publiques',
  'Marchés publics',
  'Investissements publics',
  'Budget de l\'État',
  'Fiscalité',
  'Comptabilité publique',
  'Contrôle financier',
  'Audit',
  'Ressources humaines',
  'Patrimoine',
  'Juridique',
  'Autre',
];

const LANGUAGES = [
  { code: 'fr', name: 'Français' },
  { code: 'ar', name: 'العربية' },
  { code: 'en', name: 'English' },
];

const STATUSES = [
  { value: 'draft', label: 'Draft' },
  { value: 'in_force', label: 'In Force' },
  { value: 'archived', label: 'Archived' },
  { value: 'superseded', label: 'Superseded' },
];

export const FilterPanel: React.FC<FilterPanelProps> = ({
  filters,
  onFiltersChange,
  onClear,
}) => {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    categories: true,
    languages: false,
    dates: false,
    status: false,
    advanced: false,
  });

  const toggleSection = (section: string) => {
    setExpanded(prev => ({ ...prev, [section]: !prev[section] }));
  };

  const handleCategoryToggle = (category: string) => {
    const current = filters.categories || [];
    const updated = current.includes(category)
      ? current.filter(c => c !== category)
      : [...current, category];
    onFiltersChange({ ...filters, categories: updated });
  };

  const handleLanguageToggle = (lang: string) => {
    const current = filters.languages || [];
    const updated = current.includes(lang)
      ? current.filter(l => l !== lang)
      : [...current, lang];
    onFiltersChange({ ...filters, languages: updated });
  };

  const handleStatusToggle = (status: string) => {
    const current = Array.isArray(filters.status)
      ? filters.status
      : filters.status
      ? [filters.status]
      : [];
    const updated = current.includes(status)
      ? current.filter(s => s !== status)
      : [...current, status];
    onFiltersChange({ ...filters, status: updated });
  };

  const activeFilterCount = 
    (filters.categories?.length || 0) +
    (filters.languages?.length || 0) +
    (filters.status?.length || 0) +
    (filters.date_from ? 1 : 0) +
    (filters.date_to ? 1 : 0) +
    (filters.has_tables ? 1 : 0) +
    (filters.min_confidence ? 1 : 0);

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-4">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Filter className="h-5 w-5 text-gray-600 dark:text-gray-400" />
          <h3 className="font-semibold text-gray-900 dark:text-white">Filters</h3>
          {activeFilterCount > 0 && (
            <span className="px-2 py-0.5 text-xs font-medium bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 rounded-full">
              {activeFilterCount}
            </span>
          )}
        </div>
        {activeFilterCount > 0 && (
          <button
            onClick={onClear}
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            Clear all
          </button>
        )}
      </div>

      {/* Categories */}
      <div className="mb-4">
        <button
          onClick={() => toggleSection('categories')}
          className="flex items-center justify-between w-full mb-2"
        >
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Categories
          </span>
          {expanded.categories ? (
            <ChevronUp className="h-4 w-4 text-gray-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-gray-400" />
          )}
        </button>
        {expanded.categories && (
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {CATEGORIES.map(category => (
              <label key={category} className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={filters.categories?.includes(category) || false}
                  onChange={() => handleCategoryToggle(category)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {category}
                </span>
              </label>
            ))}
          </div>
        )}
      </div>

      {/* Languages */}
      <div className="mb-4">
        <button
          onClick={() => toggleSection('languages')}
          className="flex items-center justify-between w-full mb-2"
        >
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Languages
          </span>
          {expanded.languages ? (
            <ChevronUp className="h-4 w-4 text-gray-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-gray-400" />
          )}
        </button>
        {expanded.languages && (
          <div className="space-y-2">
            {LANGUAGES.map(lang => (
              <label key={lang.code} className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={filters.languages?.includes(lang.code) || false}
                  onChange={() => handleLanguageToggle(lang.code)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {lang.name}
                </span>
              </label>
            ))}
          </div>
        )}
      </div>

      {/* Date Range */}
      <div className="mb-4">
        <button
          onClick={() => toggleSection('dates')}
          className="flex items-center justify-between w-full mb-2"
        >
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Date Range
          </span>
          {expanded.dates ? (
            <ChevronUp className="h-4 w-4 text-gray-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-gray-400" />
          )}
        </button>
        {expanded.dates && (
          <div className="space-y-3">
            <div>
              <label className="block text-xs text-gray-600 dark:text-gray-400 mb-1">
                From
              </label>
              <input
                type="date"
                value={filters.date_from || ''}
                onChange={(e) => onFiltersChange({ ...filters, date_from: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-600 dark:text-gray-400 mb-1">
                To
              </label>
              <input
                type="date"
                value={filters.date_to || ''}
                onChange={(e) => onFiltersChange({ ...filters, date_to: e.target.value })}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
              />
            </div>
          </div>
        )}
      </div>

      {/* Status */}
      <div className="mb-4">
        <button
          onClick={() => toggleSection('status')}
          className="flex items-center justify-between w-full mb-2"
        >
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Status
          </span>
          {expanded.status ? (
            <ChevronUp className="h-4 w-4 text-gray-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-gray-400" />
          )}
        </button>
        {expanded.status && (
          <div className="space-y-2">
            {STATUSES.map(status => (
              <label key={status.value} className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={filters.status?.includes(status.value) || false}
                  onChange={() => handleStatusToggle(status.value)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {status.label}
                </span>
              </label>
            ))}
          </div>
        )}
      </div>

      {/* Advanced */}
      <div>
        <button
          onClick={() => toggleSection('advanced')}
          className="flex items-center justify-between w-full mb-2"
        >
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            Advanced
          </span>
          {expanded.advanced ? (
            <ChevronUp className="h-4 w-4 text-gray-400" />
          ) : (
            <ChevronDown className="h-4 w-4 text-gray-400" />
          )}
        </button>
        {expanded.advanced && (
          <div className="space-y-3">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={filters.has_tables || false}
                onChange={(e) => onFiltersChange({ ...filters, has_tables: e.target.checked })}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700 dark:text-gray-300">
                Has tables
              </span>
            </label>
            <div>
              <label className="block text-xs text-gray-600 dark:text-gray-400 mb-1">
                Min Confidence (%)
              </label>
              <input
                type="number"
                min="0"
                max="100"
                value={filters.min_confidence || ''}
                onChange={(e) => onFiltersChange({ 
                  ...filters, 
                  min_confidence: e.target.value ? Number(e.target.value) : undefined 
                })}
                placeholder="0-100"
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:text-white"
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
