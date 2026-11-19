import React, { useState, useEffect } from 'react';
import { useVersions, VersionConflict, DocumentVersion } from '../../hooks/useVersions';
import './ConflictResolver.css';

interface ConflictResolverProps {
  conflict: VersionConflict;
  onResolved?: (resolvedVersion: DocumentVersion) => void;
  onCancel?: () => void;
}

export const ConflictResolver: React.FC<ConflictResolverProps> = ({
  conflict,
  onResolved,
  onCancel,
}) => {
  const { getVersion, resolveConflict, loading } = useVersions();
  const [versionA, setVersionA] = useState<DocumentVersion | null>(null);
  const [versionB, setVersionB] = useState<DocumentVersion | null>(null);
  const [strategy, setStrategy] = useState<'accept_a' | 'accept_b' | 'manual'>('manual');
  const [manualContent, setManualContent] = useState('');
  const [loadingVersions, setLoadingVersions] = useState(true);

  useEffect(() => {
    loadVersions();
  }, [conflict.id]);

  const loadVersions = async () => {
    setLoadingVersions(true);
    try {
      const [a, b] = await Promise.all([
        getVersion(conflict.version_a_id, true),
        getVersion(conflict.version_b_id, true),
      ]);
      setVersionA(a);
      setVersionB(b);
      
      // Set initial manual content to version B (newer)
      setManualContent(b.content || '');
    } catch (error) {
      console.error('Failed to load versions:', error);
    } finally {
      setLoadingVersions(false);
    }
  };

  const handleResolve = async () => {
    if (strategy === 'manual' && !manualContent.trim()) {
      alert('Manual content cannot be empty');
      return;
    }

    try {
      const resolvedVersion = await resolveConflict(
        conflict.id,
        strategy,
        strategy === 'manual' ? manualContent : undefined
      );
      if (onResolved) {
        onResolved(resolvedVersion);
      }
    } catch (error) {
      console.error('Failed to resolve conflict:', error);
      alert('Failed to resolve conflict. Please try again.');
    }
  };

  if (loadingVersions) {
    return (
      <div className="conflict-resolver loading">
        <div className="spinner"></div>
        <p>Loading conflict details...</p>
      </div>
    );
  }

  if (!versionA || !versionB) {
    return (
      <div className="conflict-resolver error">
        <p>Failed to load version details</p>
      </div>
    );
  }

  return (
    <div className="conflict-resolver">
      <div className="resolver-header">
        <h3>⚠️ Resolve Version Conflict</h3>
        <p>
          Two versions have conflicting changes. Choose how to resolve this conflict.
        </p>
      </div>

      <div className="conflict-info">
        <div className="info-card">
          <span className="info-label">Conflict Type:</span>
          <span className="info-value">{conflict.conflict_type}</span>
        </div>
        <div className="info-card">
          <span className="info-label">Detected:</span>
          <span className="info-value">
            {new Date(conflict.detected_at).toLocaleString()}
          </span>
        </div>
        <div className="info-card">
          <span className="info-label">Conflicting Regions:</span>
          <span className="info-value">{conflict.conflict_regions.length}</span>
        </div>
      </div>

      <div className="strategy-selector">
        <h4>Resolution Strategy</h4>
        <div className="strategy-options">
          <label className={`strategy-option ${strategy === 'accept_a' ? 'selected' : ''}`}>
            <input
              type="radio"
              name="strategy"
              value="accept_a"
              checked={strategy === 'accept_a'}
              onChange={() => setStrategy('accept_a')}
            />
            <div className="option-content">
              <div className="option-header">
                <span className="option-icon">◀️</span>
                <span className="option-title">Accept Version A</span>
              </div>
              <div className="option-description">
                Use Version {versionA.version_number} (older) and discard changes from Version {versionB.version_number}
              </div>
            </div>
          </label>

          <label className={`strategy-option ${strategy === 'accept_b' ? 'selected' : ''}`}>
            <input
              type="radio"
              name="strategy"
              value="accept_b"
              checked={strategy === 'accept_b'}
              onChange={() => setStrategy('accept_b')}
            />
            <div className="option-content">
              <div className="option-header">
                <span className="option-icon">▶️</span>
                <span className="option-title">Accept Version B</span>
              </div>
              <div className="option-description">
                Use Version {versionB.version_number} (newer) and discard changes from Version {versionA.version_number}
              </div>
            </div>
          </label>

          <label className={`strategy-option ${strategy === 'manual' ? 'selected' : ''}`}>
            <input
              type="radio"
              name="strategy"
              value="manual"
              checked={strategy === 'manual'}
              onChange={() => setStrategy('manual')}
            />
            <div className="option-content">
              <div className="option-header">
                <span className="option-icon">✏️</span>
                <span className="option-title">Manual Resolution</span>
              </div>
              <div className="option-description">
                Manually merge the changes and create a combined version
              </div>
            </div>
          </label>
        </div>
      </div>

      {strategy !== 'manual' && (
        <div className="preview-section">
          <h4>Preview</h4>
          <div className="preview-content">
            <pre>{strategy === 'accept_a' ? versionA.content : versionB.content}</pre>
          </div>
        </div>
      )}

      {strategy === 'manual' && (
        <div className="manual-editor">
          <h4>Manual Resolution Editor</h4>
          <div className="conflict-regions">
            <h5>Conflicting Regions ({conflict.conflict_regions.length})</h5>
            {conflict.conflict_regions.slice(0, 5).map((region, index) => (
              <div key={index} className="conflict-region">
                <div className="region-header">Region {index + 1}</div>
                {region.line && <div className="region-line">Line {region.line}</div>}
                <div className="region-comparison">
                  <div className="region-side">
                    <div className="region-label">Version A:</div>
                    <code>{region.version_a || region.base}</code>
                  </div>
                  <div className="region-side">
                    <div className="region-label">Version B:</div>
                    <code>{region.version_b}</code>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="editor-area">
            <label>Merged Content:</label>
            <textarea
              value={manualContent}
              onChange={(e) => setManualContent(e.target.value)}
              rows={20}
              placeholder="Edit the content to resolve conflicts..."
            />
            <div className="editor-stats">
              {manualContent.split('\n').length} lines, {manualContent.length} characters
            </div>
          </div>
        </div>
      )}

      <div className="resolver-actions">
        {onCancel && (
          <button onClick={onCancel} className="btn-secondary" disabled={loading}>
            Cancel
          </button>
        )}
        <button
          onClick={handleResolve}
          className="btn-primary resolve"
          disabled={loading || (strategy === 'manual' && !manualContent.trim())}
        >
          {loading ? 'Resolving...' : '✅ Resolve Conflict'}
        </button>
      </div>
    </div>
  );
};
