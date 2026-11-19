import React, { useState } from 'react';
import { useVersions, DocumentVersion } from '../../hooks/useVersions';
import './VersionRestore.css';

interface VersionRestoreProps {
  version: DocumentVersion;
  currentVersion: DocumentVersion;
  onRestore?: (newVersion: DocumentVersion) => void;
  onCancel?: () => void;
}

export const VersionRestore: React.FC<VersionRestoreProps> = ({
  version,
  currentVersion,
  onRestore,
  onCancel,
}) => {
  const { restoreVersion, loading } = useVersions();
  const [description, setDescription] = useState('');
  const [confirmText, setConfirmText] = useState('');

  const handleRestore = async () => {
    if (confirmText.toLowerCase() !== 'restore') {
      alert('Please type "restore" to confirm');
      return;
    }

    try {
      const newVersion = await restoreVersion(
        version.id,
        description || `Restored from version ${version.version_number}`
      );
      if (onRestore) {
        onRestore(newVersion);
      }
    } catch (error) {
      console.error('Failed to restore version:', error);
      alert('Failed to restore version. Please try again.');
    }
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleString();
  };

  const changesFromCurrent = {
    lines_added: version.changes_summary?.lines_added || 0,
    lines_removed: version.changes_summary?.lines_removed || 0,
    chars_added: version.changes_summary?.chars_added || 0,
    chars_removed: version.changes_summary?.chars_removed || 0,
  };

  return (
    <div className="version-restore">
      <div className="restore-header">
        <h3>🔄 Restore Version</h3>
        <p>You are about to restore an older version of this document.</p>
      </div>

      <div className="restore-comparison">
        <div className="version-card current">
          <div className="card-header">
            <span className="badge current">Current</span>
            <span className="version-number">Version {currentVersion.version_number}</span>
          </div>
          <div className="card-body">
            <div className="version-info">
              <span className="info-label">Created:</span>
              <span className="info-value">{formatDate(currentVersion.created_at)}</span>
            </div>
            <div className="version-info">
              <span className="info-label">Size:</span>
              <span className="info-value">
                {(currentVersion.content_size / 1024).toFixed(1)} KB
              </span>
            </div>
            {currentVersion.description && (
              <div className="version-description">
                {currentVersion.description}
              </div>
            )}
          </div>
        </div>

        <div className="arrow-icon">→</div>

        <div className="version-card restore">
          <div className="card-header">
            <span className="badge restore">Restore To</span>
            <span className="version-number">Version {version.version_number}</span>
          </div>
          <div className="card-body">
            <div className="version-info">
              <span className="info-label">Created:</span>
              <span className="info-value">{formatDate(version.created_at)}</span>
            </div>
            <div className="version-info">
              <span className="info-label">Size:</span>
              <span className="info-value">
                {(version.content_size / 1024).toFixed(1)} KB
              </span>
            </div>
            {version.description && (
              <div className="version-description">
                {version.description}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="restore-impact">
        <h4>Impact Analysis</h4>
        <div className="impact-stats">
          <div className="impact-item">
            <span className="impact-icon">📊</span>
            <span className="impact-label">Size Change:</span>
            <span className="impact-value">
              {((version.content_size - currentVersion.content_size) / 1024).toFixed(1)} KB
            </span>
          </div>
          {changesFromCurrent.lines_added > 0 && (
            <div className="impact-item">
              <span className="impact-icon">➕</span>
              <span className="impact-label">Lines will be added:</span>
              <span className="impact-value added">{changesFromCurrent.lines_added}</span>
            </div>
          )}
          {changesFromCurrent.lines_removed > 0 && (
            <div className="impact-item">
              <span className="impact-icon">➖</span>
              <span className="impact-label">Lines will be removed:</span>
              <span className="impact-value removed">{changesFromCurrent.lines_removed}</span>
            </div>
          )}
        </div>
      </div>

      <div className="restore-warning">
        <div className="warning-icon">⚠️</div>
        <div className="warning-content">
          <h4>Important Notes</h4>
          <ul>
            <li>This will create a new version (Version {currentVersion.version_number + 1})</li>
            <li>The current version will be preserved in history</li>
            <li>All users will see the restored content immediately</li>
            <li>This action can be undone by restoring back to Version {currentVersion.version_number}</li>
          </ul>
        </div>
      </div>

      <div className="restore-form">
        <div className="form-group">
          <label>Restore Description (Optional)</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Explain why you're restoring this version..."
            rows={3}
          />
        </div>

        <div className="form-group">
          <label>
            Type "restore" to confirm *
          </label>
          <input
            type="text"
            value={confirmText}
            onChange={(e) => setConfirmText(e.target.value)}
            placeholder="restore"
            autoFocus
          />
        </div>
      </div>

      <div className="restore-actions">
        {onCancel && (
          <button onClick={onCancel} className="btn-secondary" disabled={loading}>
            Cancel
          </button>
        )}
        <button
          onClick={handleRestore}
          className="btn-primary restore"
          disabled={loading || confirmText.toLowerCase() !== 'restore'}
        >
          {loading ? 'Restoring...' : '🔄 Restore Version'}
        </button>
      </div>
    </div>
  );
};
