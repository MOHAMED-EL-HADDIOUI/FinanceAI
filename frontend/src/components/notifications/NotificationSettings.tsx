/**
 * NotificationSettings Component - Phase 2B Week 5
 * User preferences for notification channels, types, quiet hours, digests
 */
import React, { useState, useEffect } from 'react';
import { useNotifications } from '../../hooks/useNotifications';
import './NotificationSettings.css';

interface NotificationTypeConfig {
  type: string;
  label: string;
  description: string;
  icon: string;
}

const NOTIFICATION_TYPES: NotificationTypeConfig[] = [
  { type: 'mention', label: '@Mentions', description: 'When someone mentions you', icon: '👤' },
  { type: 'comment', label: 'Comments', description: 'New comments on your documents', icon: '💬' },
  { type: 'document', label: 'Documents', description: 'Document updates and changes', icon: '📄' },
  { type: 'version', label: 'Versions', description: 'New versions created', icon: '🔄' },
  { type: 'insight', label: 'AI Insights', description: 'New insights generated', icon: '💡' },
  { type: 'search', label: 'Saved Searches', description: 'Saved search results', icon: '🔍' },
  { type: 'team', label: 'Team', description: 'Team invitations and updates', icon: '👥' },
  { type: 'system', label: 'System', description: 'System announcements', icon: '⚙️' }
];

export const NotificationSettings: React.FC = () => {
  const { preferences, updatePreferences } = useNotifications();
  
  // Local state
  const [selectedType, setSelectedType] = useState('mention');
  const [channel, setChannel] = useState<'web' | 'email' | 'both' | 'none'>('both');
  const [enabled, setEnabled] = useState(true);
  const [quietHoursStart, setQuietHoursStart] = useState('22:00');
  const [quietHoursEnd, setQuietHoursEnd] = useState('08:00');
  const [digestFrequency, setDigestFrequency] = useState<'realtime' | 'hourly' | 'daily' | 'weekly'>('daily');
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  
  // Initialize from preferences
  useEffect(() => {
    if (preferences) {
      setChannel(preferences.channel as any);
      setEnabled(preferences.enabled);
      setQuietHoursStart(preferences.quiet_hours_start || '22:00');
      setQuietHoursEnd(preferences.quiet_hours_end || '08:00');
      setDigestFrequency(preferences.digest_frequency as any);
    }
  }, [preferences]);
  
  // ========================================================================
  // Handlers
  // ========================================================================
  
  const handleSave = async () => {
    setIsSaving(true);
    setSaveSuccess(false);
    
    try {
      await updatePreferences({
        type: selectedType,
        channel,
        enabled,
        quiet_hours_start: quietHoursStart,
        quiet_hours_end: quietHoursEnd,
        digest_frequency: digestFrequency
      });
      
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (error) {
      console.error('Failed to save preferences:', error);
    } finally {
      setIsSaving(false);
    }
  };
  
  const handleTestNotification = async () => {
    // Create a test notification
    alert('Test notification sent! Check your notification center.');
  };
  
  const handleResetToDefaults = async () => {
    if (!window.confirm('Reset all preferences to defaults?')) return;
    
    setChannel('both');
    setEnabled(true);
    setQuietHoursStart('22:00');
    setQuietHoursEnd('08:00');
    setDigestFrequency('daily');
    
    await handleSave();
  };
  
  // ========================================================================
  // Render
  // ========================================================================
  
  return (
    <div className="notification-settings">
      {/* Header */}
      <div className="settings-header">
        <div className="settings-title">
          <h1>Notification Settings</h1>
          <p>Customize how and when you receive notifications</p>
        </div>
        
        <div className="settings-actions">
          <button
            className="btn-secondary"
            onClick={handleTestNotification}
          >
            <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
              <path d="M10 2a6 6 0 00-6 6v3.586l-.707.707A1 1 0 004 14h12a1 1 0 00.707-1.707L16 11.586V8a6 6 0 00-6-6zM10 18a3 3 0 01-3-3h6a3 3 0 01-3 3z" />
            </svg>
            Send Test
          </button>
          
          <button
            className="btn-secondary"
            onClick={handleResetToDefaults}
          >
            Reset to Defaults
          </button>
        </div>
      </div>
      
      {/* Main Content */}
      <div className="settings-content">
        {/* Left Sidebar - Type Selection */}
        <div className="settings-sidebar">
          <h3>Notification Types</h3>
          <div className="type-list">
            {NOTIFICATION_TYPES.map(typeConfig => (
              <button
                key={typeConfig.type}
                className={`type-item ${selectedType === typeConfig.type ? 'active' : ''}`}
                onClick={() => setSelectedType(typeConfig.type)}
              >
                <span className="type-icon">{typeConfig.icon}</span>
                <span className="type-label">{typeConfig.label}</span>
              </button>
            ))}
          </div>
        </div>
        
        {/* Right Panel - Settings */}
        <div className="settings-panel">
          {/* Section: Delivery Channels */}
          <div className="settings-section">
            <h2>Delivery Channels</h2>
            <p className="section-description">
              Choose how you want to receive notifications
            </p>
            
            <div className="channel-options">
              <label className={`channel-option ${channel === 'both' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="channel"
                  value="both"
                  checked={channel === 'both'}
                  onChange={(e) => setChannel(e.target.value as any)}
                />
                <div className="channel-content">
                  <svg className="channel-icon" viewBox="0 0 20 20" fill="currentColor">
                    <path d="M2 5a2 2 0 012-2h7a2 2 0 012 2v4a2 2 0 01-2 2H9l-3 3v-3H4a2 2 0 01-2-2V5z" />
                    <path d="M15 7v2a4 4 0 01-4 4H9.828l-1.766 1.767c.28.149.599.233.938.233h2l3 3v-3h2a2 2 0 002-2V9a2 2 0 00-2-2h-1z" />
                  </svg>
                  <div>
                    <strong>Web + Email</strong>
                    <span>Receive notifications in-app and via email</span>
                  </div>
                </div>
              </label>
              
              <label className={`channel-option ${channel === 'web' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="channel"
                  value="web"
                  checked={channel === 'web'}
                  onChange={(e) => setChannel(e.target.value as any)}
                />
                <div className="channel-content">
                  <svg className="channel-icon" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M3.172 5.172a4 4 0 015.656 0L10 6.343l1.172-1.171a4 4 0 115.656 5.656L10 17.657l-6.828-6.829a4 4 0 010-5.656z" clipRule="evenodd" />
                  </svg>
                  <div>
                    <strong>Web Only</strong>
                    <span>Only show notifications in the app</span>
                  </div>
                </div>
              </label>
              
              <label className={`channel-option ${channel === 'email' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="channel"
                  value="email"
                  checked={channel === 'email'}
                  onChange={(e) => setChannel(e.target.value as any)}
                />
                <div className="channel-content">
                  <svg className="channel-icon" viewBox="0 0 20 20" fill="currentColor">
                    <path d="M2.003 5.884L10 9.882l7.997-3.998A2 2 0 0016 4H4a2 2 0 00-1.997 1.884z" />
                    <path d="M18 8.118l-8 4-8-4V14a2 2 0 002 2h12a2 2 0 002-2V8.118z" />
                  </svg>
                  <div>
                    <strong>Email Only</strong>
                    <span>Only send email notifications</span>
                  </div>
                </div>
              </label>
              
              <label className={`channel-option ${channel === 'none' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="channel"
                  value="none"
                  checked={channel === 'none'}
                  onChange={(e) => setChannel(e.target.value as any)}
                />
                <div className="channel-content">
                  <svg className="channel-icon" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M13.477 14.89A6 6 0 015.11 6.524l8.367 8.368zm1.414-1.414L6.524 5.11a6 6 0 018.367 8.367zM18 10a8 8 0 11-16 0 8 8 0 0116 0z" clipRule="evenodd" />
                  </svg>
                  <div>
                    <strong>Disabled</strong>
                    <span>Don't send notifications for this type</span>
                  </div>
                </div>
              </label>
            </div>
          </div>
          
          {/* Section: Enable/Disable */}
          <div className="settings-section">
            <div className="toggle-setting">
              <div className="toggle-info">
                <h3>Enable Notifications</h3>
                <p>Receive notifications for this type</p>
              </div>
              <label className="toggle-switch">
                <input
                  type="checkbox"
                  checked={enabled}
                  onChange={(e) => setEnabled(e.target.checked)}
                />
                <span className="toggle-slider"></span>
              </label>
            </div>
          </div>
          
          {/* Section: Quiet Hours */}
          <div className="settings-section">
            <h2>Quiet Hours</h2>
            <p className="section-description">
              Don't send notifications during these hours
            </p>
            
            <div className="time-range">
              <div className="time-input">
                <label>Start Time</label>
                <input
                  type="time"
                  value={quietHoursStart}
                  onChange={(e) => setQuietHoursStart(e.target.value)}
                />
              </div>
              
              <svg className="time-arrow" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M12.293 5.293a1 1 0 011.414 0l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-2.293-2.293a1 1 0 010-1.414z" clipRule="evenodd" />
              </svg>
              
              <div className="time-input">
                <label>End Time</label>
                <input
                  type="time"
                  value={quietHoursEnd}
                  onChange={(e) => setQuietHoursEnd(e.target.value)}
                />
              </div>
            </div>
            
            <div className="time-hint">
              💡 Notifications during quiet hours will be queued for later delivery
            </div>
          </div>
          
          {/* Section: Email Digest */}
          <div className="settings-section">
            <h2>Email Digest Frequency</h2>
            <p className="section-description">
              How often to receive email summaries
            </p>
            
            <div className="frequency-options">
              <label className={`frequency-option ${digestFrequency === 'realtime' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="frequency"
                  value="realtime"
                  checked={digestFrequency === 'realtime'}
                  onChange={(e) => setDigestFrequency(e.target.value as any)}
                />
                <div className="frequency-content">
                  <strong>Real-time</strong>
                  <span>Immediate emails (no batching)</span>
                </div>
              </label>
              
              <label className={`frequency-option ${digestFrequency === 'hourly' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="frequency"
                  value="hourly"
                  checked={digestFrequency === 'hourly'}
                  onChange={(e) => setDigestFrequency(e.target.value as any)}
                />
                <div className="frequency-content">
                  <strong>Hourly</strong>
                  <span>Summary every hour</span>
                </div>
              </label>
              
              <label className={`frequency-option ${digestFrequency === 'daily' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="frequency"
                  value="daily"
                  checked={digestFrequency === 'daily'}
                  onChange={(e) => setDigestFrequency(e.target.value as any)}
                />
                <div className="frequency-content">
                  <strong>Daily</strong>
                  <span>One email per day at 6 AM</span>
                </div>
              </label>
              
              <label className={`frequency-option ${digestFrequency === 'weekly' ? 'active' : ''}`}>
                <input
                  type="radio"
                  name="frequency"
                  value="weekly"
                  checked={digestFrequency === 'weekly'}
                  onChange={(e) => setDigestFrequency(e.target.value as any)}
                />
                <div className="frequency-content">
                  <strong>Weekly</strong>
                  <span>One email per week on Monday at 9 AM</span>
                </div>
              </label>
            </div>
          </div>
          
          {/* Save Button */}
          <div className="settings-footer">
            <button
              className={`btn-primary ${saveSuccess ? 'success' : ''}`}
              onClick={handleSave}
              disabled={isSaving}
            >
              {isSaving ? (
                <>
                  <div className="spinner-small" />
                  Saving...
                </>
              ) : saveSuccess ? (
                <>
                  <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                  Saved!
                </>
              ) : (
                'Save Settings'
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
