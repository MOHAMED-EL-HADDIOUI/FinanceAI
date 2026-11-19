/**
 * Compliance Service for Data Protection Audit Logging
 * Phase 3 Week 1 Day 3
 */

import { v4 as uuidv4 } from 'uuid';

export interface ComplianceEvent {
  id: string;
  timestamp: Date;
  type:
    | 'data_access'
    | 'data_storage'
    | 'data_transfer'
    | 'data_deletion'
    | 'consent_granted'
    | 'consent_revoked'
    | 'policy_violation'
    | 'compliance_check';
  userId: string;
  userEmail?: string;
  userCountry?: string;
  action: string;
  resource: string;
  sourceRegion?: string;
  destinationRegion?: string;
  dataType?: string;
  regulation?: string;
  result: 'allowed' | 'denied' | 'warning';
  reason?: string;
  metadata?: Record<string, any>;
  ipAddress?: string;
  userAgent?: string;
}

export interface ComplianceReport {
  period: { start: Date; end: Date };
  totalEvents: number;
  eventsByType: Record<string, number>;
  eventsByRegulation: Record<string, number>;
  violations: ComplianceEvent[];
  warnings: ComplianceEvent[];
  dataTransfers: {
    total: number;
    allowed: number;
    denied: number;
    byRoute: Record<string, number>;
  };
  consentChanges: {
    granted: number;
    revoked: number;
  };
  deletions: number;
}

export interface ConsentRecord {
  id: string;
  userId: string;
  purpose: string;
  dataTypes: string[];
  granted: boolean;
  grantedAt?: Date;
  revokedAt?: Date;
  expiresAt?: Date;
  region: string;
  regulation: string;
}

export class ComplianceService {
  private events: ComplianceEvent[] = [];
  private consents: Map<string, ConsentRecord[]> = new Map();
  private maxEventHistory = 10000;

  /**
   * Log compliance event
   */
  logEvent(event: Omit<ComplianceEvent, 'id' | 'timestamp'>): ComplianceEvent {
    const fullEvent: ComplianceEvent = {
      id: uuidv4(),
      timestamp: new Date(),
      ...event,
    };

    this.events.push(fullEvent);

    // Maintain max history size
    if (this.events.length > this.maxEventHistory) {
      this.events = this.events.slice(-this.maxEventHistory);
    }

    // Log to console for critical events
    if (fullEvent.result === 'denied' || fullEvent.type === 'policy_violation') {
      console.warn('Compliance violation:', fullEvent);
    }

    return fullEvent;
  }

  /**
   * Log data access
   */
  logDataAccess(
    userId: string,
    resource: string,
    region: string,
    options?: {
      userEmail?: string;
      userCountry?: string;
      dataType?: string;
      ipAddress?: string;
      userAgent?: string;
    }
  ): ComplianceEvent {
    return this.logEvent({
      type: 'data_access',
      userId,
      action: 'access',
      resource,
      sourceRegion: region,
      result: 'allowed',
      ...options,
    });
  }

  /**
   * Log data storage
   */
  logDataStorage(
    userId: string,
    resource: string,
    region: string,
    dataType: string,
    result: 'allowed' | 'denied',
    reason?: string,
    options?: {
      userEmail?: string;
      userCountry?: string;
      regulation?: string;
    }
  ): ComplianceEvent {
    return this.logEvent({
      type: 'data_storage',
      userId,
      action: 'store',
      resource,
      sourceRegion: region,
      dataType,
      result,
      reason,
      ...options,
    });
  }

  /**
   * Log data transfer
   */
  logDataTransfer(
    userId: string,
    resource: string,
    sourceRegion: string,
    destinationRegion: string,
    dataType: string,
    result: 'allowed' | 'denied',
    reason?: string,
    options?: {
      userEmail?: string;
      userCountry?: string;
      regulation?: string;
    }
  ): ComplianceEvent {
    return this.logEvent({
      type: 'data_transfer',
      userId,
      action: 'transfer',
      resource,
      sourceRegion,
      destinationRegion,
      dataType,
      result,
      reason,
      ...options,
    });
  }

  /**
   * Log data deletion
   */
  logDataDeletion(
    userId: string,
    resource: string,
    region: string,
    dataType?: string,
    options?: {
      userEmail?: string;
      reason?: string;
    }
  ): ComplianceEvent {
    return this.logEvent({
      type: 'data_deletion',
      userId,
      action: 'delete',
      resource,
      sourceRegion: region,
      dataType,
      result: 'allowed',
      ...options,
    });
  }

  /**
   * Grant consent
   */
  grantConsent(
    userId: string,
    purpose: string,
    dataTypes: string[],
    region: string,
    regulation: string,
    expiresIn?: number // days
  ): ConsentRecord {
    const consent: ConsentRecord = {
      id: uuidv4(),
      userId,
      purpose,
      dataTypes,
      granted: true,
      grantedAt: new Date(),
      expiresAt: expiresIn
        ? new Date(Date.now() + expiresIn * 24 * 60 * 60 * 1000)
        : undefined,
      region,
      regulation,
    };

    // Store consent
    const userConsents = this.consents.get(userId) || [];
    userConsents.push(consent);
    this.consents.set(userId, userConsents);

    // Log event
    this.logEvent({
      type: 'consent_granted',
      userId,
      action: 'grant_consent',
      resource: purpose,
      sourceRegion: region,
      regulation,
      result: 'allowed',
      metadata: { dataTypes, expiresAt: consent.expiresAt },
    });

    return consent;
  }

  /**
   * Revoke consent
   */
  revokeConsent(userId: string, consentId: string): boolean {
    const userConsents = this.consents.get(userId);
    if (!userConsents) return false;

    const consent = userConsents.find((c) => c.id === consentId);
    if (!consent) return false;

    consent.granted = false;
    consent.revokedAt = new Date();

    // Log event
    this.logEvent({
      type: 'consent_revoked',
      userId,
      action: 'revoke_consent',
      resource: consent.purpose,
      sourceRegion: consent.region,
      regulation: consent.regulation,
      result: 'allowed',
      metadata: { dataTypes: consent.dataTypes },
    });

    return true;
  }

  /**
   * Check if user has active consent
   */
  hasConsent(
    userId: string,
    purpose: string,
    dataType: string
  ): boolean {
    const userConsents = this.consents.get(userId);
    if (!userConsents) return false;

    const now = new Date();

    return userConsents.some(
      (consent) =>
        consent.granted &&
        consent.purpose === purpose &&
        consent.dataTypes.includes(dataType) &&
        (!consent.expiresAt || consent.expiresAt > now) &&
        !consent.revokedAt
    );
  }

  /**
   * Get user consents
   */
  getUserConsents(userId: string): ConsentRecord[] {
    return this.consents.get(userId) || [];
  }

  /**
   * Get active consents
   */
  getActiveConsents(userId: string): ConsentRecord[] {
    const userConsents = this.getUserConsents(userId);
    const now = new Date();

    return userConsents.filter(
      (consent) =>
        consent.granted &&
        (!consent.expiresAt || consent.expiresAt > now) &&
        !consent.revokedAt
    );
  }

  /**
   * Generate compliance report
   */
  generateReport(startDate: Date, endDate: Date): ComplianceReport {
    const periodEvents = this.events.filter(
      (event) => event.timestamp >= startDate && event.timestamp <= endDate
    );

    // Event counts by type
    const eventsByType: Record<string, number> = {};
    periodEvents.forEach((event) => {
      eventsByType[event.type] = (eventsByType[event.type] || 0) + 1;
    });

    // Event counts by regulation
    const eventsByRegulation: Record<string, number> = {};
    periodEvents.forEach((event) => {
      if (event.regulation) {
        eventsByRegulation[event.regulation] =
          (eventsByRegulation[event.regulation] || 0) + 1;
      }
    });

    // Violations and warnings
    const violations = periodEvents.filter(
      (event) => event.result === 'denied' || event.type === 'policy_violation'
    );
    const warnings = periodEvents.filter((event) => event.result === 'warning');

    // Data transfers
    const transfers = periodEvents.filter((event) => event.type === 'data_transfer');
    const transfersByRoute: Record<string, number> = {};
    transfers.forEach((transfer) => {
      if (transfer.sourceRegion && transfer.destinationRegion) {
        const route = `${transfer.sourceRegion}->${transfer.destinationRegion}`;
        transfersByRoute[route] = (transfersByRoute[route] || 0) + 1;
      }
    });

    // Consent changes
    const consentGranted = periodEvents.filter(
      (event) => event.type === 'consent_granted'
    ).length;
    const consentRevoked = periodEvents.filter(
      (event) => event.type === 'consent_revoked'
    ).length;

    // Deletions
    const deletions = periodEvents.filter(
      (event) => event.type === 'data_deletion'
    ).length;

    return {
      period: { start: startDate, end: endDate },
      totalEvents: periodEvents.length,
      eventsByType,
      eventsByRegulation,
      violations,
      warnings,
      dataTransfers: {
        total: transfers.length,
        allowed: transfers.filter((t) => t.result === 'allowed').length,
        denied: transfers.filter((t) => t.result === 'denied').length,
        byRoute: transfersByRoute,
      },
      consentChanges: {
        granted: consentGranted,
        revoked: consentRevoked,
      },
      deletions,
    };
  }

  /**
   * Export compliance report as JSON
   */
  exportReport(startDate: Date, endDate: Date): string {
    const report = this.generateReport(startDate, endDate);
    return JSON.stringify(report, null, 2);
  }

  /**
   * Get events by user
   */
  getUserEvents(userId: string, limit?: number): ComplianceEvent[] {
    const userEvents = this.events.filter((event) => event.userId === userId);
    return limit ? userEvents.slice(-limit) : userEvents;
  }

  /**
   * Get events by type
   */
  getEventsByType(
    type: ComplianceEvent['type'],
    limit?: number
  ): ComplianceEvent[] {
    const typeEvents = this.events.filter((event) => event.type === type);
    return limit ? typeEvents.slice(-limit) : typeEvents;
  }

  /**
   * Get violations
   */
  getViolations(limit?: number): ComplianceEvent[] {
    const violations = this.events.filter(
      (event) => event.result === 'denied' || event.type === 'policy_violation'
    );
    return limit ? violations.slice(-limit) : violations;
  }

  /**
   * Search events
   */
  searchEvents(query: {
    userId?: string;
    type?: ComplianceEvent['type'];
    result?: ComplianceEvent['result'];
    regulation?: string;
    startDate?: Date;
    endDate?: Date;
  }): ComplianceEvent[] {
    return this.events.filter((event) => {
      if (query.userId && event.userId !== query.userId) return false;
      if (query.type && event.type !== query.type) return false;
      if (query.result && event.result !== query.result) return false;
      if (query.regulation && event.regulation !== query.regulation) return false;
      if (query.startDate && event.timestamp < query.startDate) return false;
      if (query.endDate && event.timestamp > query.endDate) return false;
      return true;
    });
  }

  /**
   * Clear old events
   */
  clearOldEvents(olderThan: Date): number {
    const initialLength = this.events.length;
    this.events = this.events.filter((event) => event.timestamp >= olderThan);
    return initialLength - this.events.length;
  }

  /**
   * Get statistics
   */
  getStatistics(): {
    totalEvents: number;
    totalConsents: number;
    activeConsents: number;
    violations: number;
    warnings: number;
  } {
    let totalConsents = 0;
    let activeConsents = 0;
    const now = new Date();

    for (const userConsents of this.consents.values()) {
      totalConsents += userConsents.length;
      activeConsents += userConsents.filter(
        (c) =>
          c.granted &&
          (!c.expiresAt || c.expiresAt > now) &&
          !c.revokedAt
      ).length;
    }

    return {
      totalEvents: this.events.length,
      totalConsents,
      activeConsents,
      violations: this.events.filter(
        (e) => e.result === 'denied' || e.type === 'policy_violation'
      ).length,
      warnings: this.events.filter((e) => e.result === 'warning').length,
    };
  }
}

export const complianceService = new ComplianceService();
