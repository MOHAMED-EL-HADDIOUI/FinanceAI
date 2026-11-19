import React, { useEffect, useState } from 'react';
import { useVersions, DocumentVersion, VersionDiff } from '../../hooks/useVersions';
import './VersionCompare.css';

interface VersionCompareProps {
  versionA: DocumentVersion;
  versionB: DocumentVersion;
  onClose?: () => void;
}

export const VersionCompare: React.FC<VersionCompareProps> = ({
  versionA,
  versionB,
  onClose,
}) => {
  const { generateDiff, getVersion } = useVersions();
  const [diff, setDiff] = useState<VersionDiff | null>(null);
  const [viewMode, setViewMode] = useState<'unified' | 'split' | 'inline'>('split');
  const [contentA, setContentA] = useState<string>('');
  const [contentB, setContentB] = useState<string>('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDiff();
    loadContents();
  }, [versionA.id, versionB.id, viewMode]);

  const loadDiff = async () => {
    setLoading(true);
    try {
      const diffData = await generateDiff(versionB.id, versionA.id, viewMode);
      setDiff(diffData);
    } catch (error) {
      console.error('Failed to load diff:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadContents = async () => {
    try {
      const [a, b] = await Promise.all([
        getVersion(versionA.id, true),
        getVersion(versionB.id, true),
      ]);
      setContentA(a.content || '');
      setContentB(b.content || '');
    } catch (error) {
      console.error('Failed to load contents:', error);
    }
  };

  const renderUnifiedDiff = () => {
    if (!diff || !diff.diff_content.lines) return null;

    return (
      <div className="unified-diff">
        <pre>
          {diff.diff_content.lines.map((line, index) => {
            let className = 'diff-line';
            if (typeof line === 'string') {
              if (line.startsWith('+')) className += ' added';
              else if (line.startsWith('-')) className += ' removed';
              else if (line.startsWith('@@')) className += ' hunk-header';
            }
            
            return (
              <div key={index} className={className}>
                {String(line)}
              </div>
            );
          })}
        </pre>
      </div>
    );
  };

  const renderSplitDiff = () => {
    const linesA = contentA.split('\n');
    const linesB = contentB.split('\n');
    const maxLines = Math.max(linesA.length, linesB.length);

    return (
      <div className="split-diff">
        <div className="split-pane">
          <div className="pane-header">
            <h4>Version {versionA.version_number}</h4>
            <span className="version-date">
              {new Date(versionA.created_at).toLocaleString()}
            </span>
          </div>
          <div className="pane-content">
            <pre>
              {linesA.map((line, index) => (
                <div key={index} className="diff-line">
                  <span className="line-number">{index + 1}</span>
                  <span className="line-content">{line}</span>
                </div>
              ))}
            </pre>
          </div>
        </div>

        <div className="split-pane">
          <div className="pane-header">
            <h4>Version {versionB.version_number}</h4>
            <span className="version-date">
              {new Date(versionB.created_at).toLocaleString()}
            </span>
          </div>
          <div className="pane-content">
            <pre>
              {linesB.map((line, index) => (
                <div key={index} className="diff-line">
                  <span className="line-number">{index + 1}</span>
                  <span className="line-content">{line}</span>
                </div>
              ))}
            </pre>
          </div>
        </div>
      </div>
    );
  };

  const renderInlineDiff = () => {
    if (!diff || !diff.diff_content.lines) return null;

    return (
      <div className="inline-diff">
        <pre>
          {diff.diff_content.lines.map((line, index) => {
            let className = 'diff-line';
            if (typeof line === 'string') {
              if (line.startsWith('+ ')) className += ' added';
              else if (line.startsWith('- ')) className += ' removed';
              else if (line.startsWith('? ')) className += ' hint';
            }
            
            return (
              <div key={index} className={className}>
                {String(line)}
              </div>
            );
          })}
        </pre>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="version-compare loading">
        <div className="spinner"></div>
        <p>Generating diff...</p>
      </div>
    );
  }

  return (
    <div className="version-compare">
      <div className="compare-header">
        <h3>Compare Versions</h3>
        <div className="compare-controls">
          <div className="view-mode-selector">
            <button
              className={viewMode === 'split' ? 'active' : ''}
              onClick={() => setViewMode('split')}
            >
              Split View
            </button>
            <button
              className={viewMode === 'unified' ? 'active' : ''}
              onClick={() => setViewMode('unified')}
            >
              Unified
            </button>
            <button
              className={viewMode === 'inline' ? 'active' : ''}
              onClick={() => setViewMode('inline')}
            >
              Inline
            </button>
          </div>
          {onClose && (
            <button onClick={onClose} className="btn-close">
              ✕
            </button>
          )}
        </div>
      </div>

      {diff && (
        <div className="diff-stats">
          <div className="stat-card">
            <span className="stat-label">Lines Added</span>
            <span className="stat-value added">+{diff.lines_added}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Lines Removed</span>
            <span className="stat-value removed">-{diff.lines_removed}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Lines Changed</span>
            <span className="stat-value">{diff.lines_changed}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Characters</span>
            <span className="stat-value">
              {diff.chars_added > 0 && `+${diff.chars_added} `}
              {diff.chars_removed > 0 && `-${diff.chars_removed}`}
            </span>
          </div>
        </div>
      )}

      <div className="diff-container">
        {viewMode === 'unified' && renderUnifiedDiff()}
        {viewMode === 'split' && renderSplitDiff()}
        {viewMode === 'inline' && renderInlineDiff()}
      </div>
    </div>
  );
};
