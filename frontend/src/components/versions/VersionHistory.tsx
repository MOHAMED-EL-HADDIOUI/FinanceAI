import React, { useEffect, useState } from 'react';
import { useVersions, DocumentVersion } from '../../hooks/useVersions';
import './VersionHistory.css';

interface VersionHistoryProps {
  documentId: string;
  onVersionSelect?: (version: DocumentVersion) => void;
  onCompare?: (versionA: DocumentVersion, versionB: DocumentVersion) => void;
}

export const VersionHistory: React.FC<VersionHistoryProps> = ({
  documentId,
  onVersionSelect,
  onCompare,
}) => {
  const {
    versions,
    currentVersion,
    loading,
    error,
    listVersions,
    getCurrentVersion,
    restoreVersion,
    addTag,
  } = useVersions();

  const [selectedVersions, setSelectedVersions] = useState<string[]>([]);
  const [showTagModal, setShowTagModal] = useState<string | null>(null);
  const [tagName, setTagName] = useState('');
  const [tagDescription, setTagDescription] = useState('');
  const [tagColor, setTagColor] = useState('#3b82f6');

  useEffect(() => {
    if (documentId) {
      listVersions(documentId);
      getCurrentVersion(documentId, false);
    }
  }, [documentId]);

  const handleVersionClick = (version: DocumentVersion) => {
    if (onVersionSelect) {
      onVersionSelect(version);
    }
  };

  const handleCheckboxChange = (versionId: string) => {
    setSelectedVersions(prev => {
      if (prev.includes(versionId)) {
        return prev.filter(id => id !== versionId);
      } else if (prev.length < 2) {
        return [...prev, versionId];
      } else {
        // Replace oldest selection
        return [prev[1], versionId];
      }
    });
  };

  const handleCompare = () => {
    if (selectedVersions.length === 2 && onCompare) {
      const versionA = versions.find(v => v.id === selectedVersions[0]);
      const versionB = versions.find(v => v.id === selectedVersions[1]);
      if (versionA && versionB) {
        onCompare(versionA, versionB);
      }
    }
  };

  const handleRestore = async (versionId: string) => {
    if (!confirm('Restore this version? This will create a new version with the old content.')) {
      return;
    }
    try {
      await restoreVersion(versionId, 'Manual restore from version history');
      alert('Version restored successfully!');
    } catch (err) {
      console.error('Failed to restore version:', err);
    }
  };

  const handleAddTag = async (versionId: string) => {
    if (!tagName.trim()) {
      alert('Tag name is required');
      return;
    }
    try {
      await addTag(versionId, {
        name: tagName,
        description: tagDescription,
        color: tagColor,
      });
      setShowTagModal(null);
      setTagName('');
      setTagDescription('');
      setTagColor('#3b82f6');
      alert('Tag added successfully!');
      listVersions(documentId);
    } catch (err) {
      console.error('Failed to add tag:', err);
    }
  };

  const formatDate = (dateString: string): string => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  const formatSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes}B`;
    if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)}KB`;
    return `${(bytes / 1048576).toFixed(1)}MB`;
  };

  if (loading && versions.length === 0) {
    return (
      <div className="version-history loading">
        <div className="spinner"></div>
        <p>Loading version history...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="version-history error">
        <p>Error: {error}</p>
      </div>
    );
  }

  return (
    <div className="version-history">
      <div className="history-header">
        <h3>Version History</h3>
        {selectedVersions.length === 2 && (
          <button onClick={handleCompare} className="btn-compare">
            Compare Selected
          </button>
        )}
      </div>

      <div className="version-timeline">
        {versions.map((version, index) => {
          const isSelected = selectedVersions.includes(version.id);
          const isCurrent = version.is_current;
          const previousVersion = versions[index + 1];

          return (
            <div
              key={version.id}
              className={`version-item ${isCurrent ? 'current' : ''} ${isSelected ? 'selected' : ''}`}
            >
              <div className="version-checkbox">
                <input
                  type="checkbox"
                  checked={isSelected}
                  onChange={() => handleCheckboxChange(version.id)}
                  disabled={selectedVersions.length === 2 && !isSelected}
                />
              </div>

              <div className="version-marker">
                <div className="version-dot"></div>
                {index < versions.length - 1 && <div className="version-line"></div>}
              </div>

              <div className="version-content" onClick={() => handleVersionClick(version)}>
                <div className="version-header-row">
                  <div className="version-number">
                    Version {version.version_number}
                    {isCurrent && <span className="current-badge">Current</span>}
                  </div>
                  <div className="version-date">{formatDate(version.created_at)}</div>
                </div>

                <div className="version-type">
                  <span className={`type-badge type-${version.version_type}`}>
                    {version.version_type}
                  </span>
                  {version.tags && version.tags.length > 0 && (
                    <div className="version-tags">
                      {version.tags.map((tag, i) => (
                        <span key={i} className="tag-badge">
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {version.description && (
                  <div className="version-description">{version.description}</div>
                )}

                <div className="version-stats">
                  <span className="stat">
                    <span className="stat-icon">📄</span>
                    {formatSize(version.content_size)}
                  </span>
                  {version.changes_summary && (
                    <>
                      {version.changes_summary.lines_added > 0 && (
                        <span className="stat added">
                          +{version.changes_summary.lines_added} lines
                        </span>
                      )}
                      {version.changes_summary.lines_removed > 0 && (
                        <span className="stat removed">
                          -{version.changes_summary.lines_removed} lines
                        </span>
                      )}
                    </>
                  )}
                </div>

                <div className="version-actions">
                  {!isCurrent && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRestore(version.id);
                      }}
                      className="btn-action"
                      title="Restore this version"
                    >
                      ↺ Restore
                    </button>
                  )}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setShowTagModal(version.id);
                    }}
                    className="btn-action"
                    title="Add tag"
                  >
                    🏷️ Tag
                  </button>
                  {previousVersion && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (onCompare) {
                          onCompare(version, previousVersion);
                        }
                      }}
                      className="btn-action"
                      title="Compare with previous"
                    >
                      ⚖️ Diff
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {versions.length === 0 && (
        <div className="empty-state">
          <p>No version history yet</p>
        </div>
      )}

      {/* Tag Modal */}
      {showTagModal && (
        <div className="modal-overlay" onClick={() => setShowTagModal(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h4>Add Version Tag</h4>
              <button onClick={() => setShowTagModal(null)} className="btn-close">
                ✕
              </button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label>Tag Name *</label>
                <input
                  type="text"
                  value={tagName}
                  onChange={(e) => setTagName(e.target.value)}
                  placeholder="e.g., v1.0, Q4-Review, Final"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea
                  value={tagDescription}
                  onChange={(e) => setTagDescription(e.target.value)}
                  placeholder="Optional description"
                  rows={3}
                />
              </div>
              <div className="form-group">
                <label>Color</label>
                <div className="color-picker">
                  <input
                    type="color"
                    value={tagColor}
                    onChange={(e) => setTagColor(e.target.value)}
                  />
                  <span>{tagColor}</span>
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button onClick={() => setShowTagModal(null)} className="btn-secondary">
                Cancel
              </button>
              <button
                onClick={() => showTagModal && handleAddTag(showTagModal)}
                className="btn-primary"
              >
                Add Tag
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
