/**
 * Notifications Components - Phase 2B Week 5
 * Barrel exports for all notification components
 */

export { NotificationBell } from './NotificationBell';
export { NotificationCenter } from './NotificationCenter';
export { NotificationSettings } from './NotificationSettings';
export { RuleBuilder } from './RuleBuilder';
export { DigestPreview } from './DigestPreview';
export { MentionAutocomplete } from './MentionAutocomplete';

// Re-export types from hook for convenience
export type {
  Notification,
  NotificationPreference,
  NotificationRule,
  NotificationStats,
  EngagementMetrics,
  TypeDistribution,
} from '../../hooks/useNotifications';
