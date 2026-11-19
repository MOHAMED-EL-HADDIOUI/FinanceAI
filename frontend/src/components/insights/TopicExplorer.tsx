/**
 * TopicExplorer Component
 * 
 * Visual topic exploration:
 * - Topic tags display
 * - Related documents by topic
 * - Topic popularity trends
 * - Manual topic management
 */

import React, { useState, useEffect } from 'react';
import useInsights from '../../hooks/useInsights';
import './TopicExplorer.css';

interface TopicExplorerProps {
  documentId: string;
}

const TopicExplorer: React.FC<TopicExplorerProps> = ({ documentId }) => {
  const { insight, trendingTopics, fetchTrendingTopics } = useInsights({ documentId });
  const [selectedTopic, setSelectedTopic] = useState<string | null>(null);

  useEffect(() => {
    fetchTrendingTopics(20);
  }, [fetchTrendingTopics]);

  if (!insight) {
    return (
      <div className="topic-explorer">
        <div className="topic-explorer__empty">
          <span className="topic-explorer__empty-icon">🏷️</span>
          <p>No topics available</p>
        </div>
      </div>
    );
  }

  const { topics } = insight;

  return (
    <div className="topic-explorer">
      <div className="topic-explorer__header">
        <h3>Topics</h3>
        <span className="topic-explorer__count">
          {topics.topics?.length || 0} identified
        </span>
      </div>

      {/* Document Topics */}
      {topics.topics && topics.topics.length > 0 && (
        <div className="topic-explorer__section">
          <h4>Document Topics</h4>
          <div className="topic-explorer__cloud">
            {topics.topics.map((topic, idx) => (
              <button
                key={idx}
                className={`topic-explorer__tag ${selectedTopic === topic ? 'selected' : ''}`}
                onClick={() => setSelectedTopic(topic)}
                style={{
                  fontSize: `${Math.max(12, 16 - idx)}px`
                }}
              >
                {topic}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Categories */}
      {topics.categories && topics.categories.length > 0 && (
        <div className="topic-explorer__section">
          <h4>Categories</h4>
          <div className="topic-explorer__categories">
            {topics.categories.map((cat, idx) => (
              <span key={idx} className="topic-explorer__category">
                📁 {cat}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Keywords */}
      {topics.keywords && topics.keywords.length > 0 && (
        <div className="topic-explorer__section">
          <h4>Top Keywords</h4>
          <div className="topic-explorer__keywords">
            {topics.keywords.slice(0, 15).map((keyword, idx) => (
              <span key={idx} className="topic-explorer__keyword">
                {keyword}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Trending Topics Across Workspace */}
      {trendingTopics.length > 0 && (
        <div className="topic-explorer__section">
          <h4>Trending in Workspace</h4>
          <div className="topic-explorer__trending">
            {trendingTopics.slice(0, 10).map((tag) => (
              <div key={tag.id} className="topic-explorer__trending-item">
                <div className="topic-explorer__trending-info">
                  <span className="topic-explorer__trending-name">{tag.name}</span>
                  <span className="topic-explorer__trending-count">
                    {tag.statistics.document_count} docs
                  </span>
                </div>
                <div className="topic-explorer__trending-bar">
                  <div
                    className="topic-explorer__trending-fill"
                    style={{
                      width: `${Math.min(100, tag.statistics.document_count * 10)}%`
                    }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Entities */}
      {topics.entities && (
        <div className="topic-explorer__entities">
          {topics.entities.people && topics.entities.people.length > 0 && (
            <div className="topic-explorer__section">
              <h4>👤 People Mentioned</h4>
              <div className="topic-explorer__entity-list">
                {topics.entities.people.map((person, idx) => (
                  <span key={idx} className="topic-explorer__entity">
                    {person}
                  </span>
                ))}
              </div>
            </div>
          )}

          {topics.entities.organizations && topics.entities.organizations.length > 0 && (
            <div className="topic-explorer__section">
              <h4>🏢 Organizations</h4>
              <div className="topic-explorer__entity-list">
                {topics.entities.organizations.map((org, idx) => (
                  <span key={idx} className="topic-explorer__entity">
                    {org}
                  </span>
                ))}
              </div>
            </div>
          )}

          {topics.entities.places && topics.entities.places.length > 0 && (
            <div className="topic-explorer__section">
              <h4>📍 Places</h4>
              <div className="topic-explorer__entity-list">
                {topics.entities.places.map((place, idx) => (
                  <span key={idx} className="topic-explorer__entity">
                    {place}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default TopicExplorer;
