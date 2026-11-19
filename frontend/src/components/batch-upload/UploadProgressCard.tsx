/**
 * Upload Progress Card Component
 * Shows individual file upload/processing status
 */
"use client";
import React from 'react';
import { BatchFile } from '../../hooks/useBatchUpload';

interface UploadProgressCardProps {
  file: BatchFile;
}

const statusIcons: Record<string, string> = {
  pending: '⏳',
  uploading: '📤',
  processing: '⚙️',
  completed: '✅',
  failed: '❌',
  skipped: '⏭️',
};

const statusColors: Record<string, string> = {
  pending: 'text-gray-600 dark:text-gray-400',
  uploading: 'text-blue-600 dark:text-blue-400',
  processing: 'text-yellow-600 dark:text-yellow-400',
  completed: 'text-green-600 dark:text-green-400',
  failed: 'text-red-600 dark:text-red-400',
  skipped: 'text-gray-500 dark:text-gray-500',
};

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function UploadProgressCard({ file }: UploadProgressCardProps) {
  const icon = statusIcons[file.status] || '📄';
  const colorClass = statusColors[file.status] || 'text-gray-600';

  return (
    <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-4 bg-white dark:bg-gray-800 shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-start gap-2 flex-1 min-w-0">
          <span className="text-2xl">{icon}</span>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
              {file.file.name}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              {formatFileSize(file.file.size)}
            </p>
          </div>
        </div>
        <span className={`text-xs font-medium ${colorClass} capitalize whitespace-nowrap`}>
          {file.status}
        </span>
      </div>

      {/* Progress Bar */}
      {(file.status === 'uploading' || file.status === 'processing') && (
        <div className="mb-3">
          <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-500 dark:bg-blue-400 transition-all duration-300"
              style={{ width: `${file.progress}%` }}
            />
          </div>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-1 text-right">
            {file.progress.toFixed(0)}%
          </p>
        </div>
      )}

      {/* Processing Stages */}
      {file.processingStages && file.status === 'processing' && (
        <div className="mb-3 space-y-1">
          <p className="text-xs font-medium text-gray-700 dark:text-gray-300 mb-2">
            Processing stages:
          </p>
          {Object.entries(file.processingStages).map(([stage, status]) => (
            <div key={stage} className="flex items-center gap-2 text-xs">
              <span>
                {status === true ? '✓' : status === false ? '✗' : status === 'not_needed' ? '⊝' : '⏳'}
              </span>
              <span className="text-gray-600 dark:text-gray-400 capitalize">
                {stage.replace('_', ' ')}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* OCR Confidence */}
      {file.ocrConfidence !== undefined && file.status === 'completed' && (
        <div className="mb-2">
          <p className="text-xs text-gray-600 dark:text-gray-400">
            OCR Confidence: <span className="font-medium">{file.ocrConfidence.toFixed(1)}%</span>
            {file.ocrConfidence < 70 && (
              <span className="ml-2 text-yellow-600 dark:text-yellow-400">⚠️ Low quality</span>
            )}
          </p>
        </div>
      )}

      {/* Error Message */}
      {file.error && (
        <div className="mt-2 p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded">
          <p className="text-xs text-red-700 dark:text-red-300">{file.error}</p>
        </div>
      )}

      {/* Document Link */}
      {file.documentId && file.status === 'completed' && (
        <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
          <a
            href={`/documents/${file.documentId}`}
            className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
          >
            View document →
          </a>
        </div>
      )}
    </div>
  );
}
