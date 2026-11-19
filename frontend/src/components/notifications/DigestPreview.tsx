/**
 * DigestPreview Component - Phase 2B Week 5
 * Preview email digest content
 */
import React, { useState, useEffect } from 'react';
import { useNotifications } from '../../hooks/useNotifications';
import './DigestPreview.css';

export const DigestPreview: React.FC = () => {
  const { notifications } = useNotifications();
  const [frequency, setFrequency] = useState<'daily' | 'weekly'>('daily');
  const [preview, setPreview] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  
  // Fetch preview on mount and frequency change
  useEffect(() => {
    fetchPreview();
  }, [frequency]);
  
  const fetchPreview = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`/api/notifications/digest/preview?frequency=${frequency}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      setPreview(data.preview);
    } catch (error) {
      console.error('Failed to fetch preview:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const handleTriggerDigest = async () => {
    if (!window.confirm(`Send ${frequency} digest now?`)) return;
    
    try {
      const token = localStorage.getItem('token');
      await fetch(`/api/notifications/digest/trigger?frequency=${frequency}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      alert('Digest sent!');
    } catch (error) {
      console.error('Failed to trigger digest:', error);
      alert('Failed to send digest');
    }
  };
  
  return (
    <div className="digest-preview">
      <div className="preview-header">
        <h2>Email Digest Preview</h2>
        <div className="frequency-selector">
          <button
            className={frequency === 'daily' ? 'active' : ''}
            onClick={() => setFrequency('daily')}
          >
            Daily
          </button>
          <button
            className={frequency === 'weekly' ? 'active' : ''}
            onClick={() => setFrequency('weekly')}
          >
            Weekly
          </button>
        </div>
      </div>
      
      {isLoading ? (
        <div className="preview-loading">
          <div className="spinner" />
          <p>Loading preview...</p>
        </div>
      ) : preview ? (
        <>
          <div className="preview-info">
            <p>
              This {frequency} digest includes <strong>{preview.notification_count}</strong> top notifications
            </p>
            <button className="btn-primary" onClick={handleTriggerDigest}>
              Send Test Digest
            </button>
          </div>
          
          <div className="preview-email">
            <div className="email-header">
              <h3>📬 Your {frequency === 'daily' ? 'Daily' : 'Weekly'} Digest</h3>
              <p>Hi, here's what happened recently.</p>
            </div>
            
            <div className="email-body">
              {preview.notifications.map((notif: any) => (
                <div key={notif.id} className="email-notification">
                  <div className="email-notif-title">{notif.title}</div>
                  <div className="email-notif-message">{notif.message}</div>
                  <div className="email-notif-time">{new Date(notif.created_at).toLocaleString()}</div>
                </div>
              ))}
            </div>
            
            <div className="email-footer">
              <button className="email-cta">View All Notifications</button>
              <p className="email-unsubscribe">
                <a href="#">Update preferences</a> · <a href="#">Unsubscribe</a>
              </p>
            </div>
          </div>
        </>
      ) : (
        <div className="preview-empty">
          <p>No notifications to preview</p>
        </div>
      )}
    </div>
  );
};
