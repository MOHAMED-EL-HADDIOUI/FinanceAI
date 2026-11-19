/**
 * Data Residency Service for Multi-Region Compliance
 * Phase 3 Week 1 Day 3
 */

import { CDNRegion, getCDNConfig } from '../config/cdn.config';
import { geoipService } from '../utils/geoip';

export interface ResidencyRule {
  id: string;
  region: string;
  countries: string[];
  dataTypes: string[];
  restrictions: {
    canStore: boolean;
    canProcess: boolean;
    canTransfer: boolean;
    transferWhitelist?: string[]; // Allowed destination regions
  };
  regulation: 'GDPR' | 'CCPA' | 'LGPD' | 'PIPEDA' | 'PDPA' | 'OTHER';
  priority: number; // Higher = more restrictive
}

export interface ResidencyCheck {
  allowed: boolean;
  reason?: string;
  suggestedRegion?: string;
  regulations: string[];
}

export interface DataTransferRequest {
  dataType: string;
  sourceRegion: string;
  destinationRegion: string;
  userId: string;
  userCountry: string;
}

export interface DataStorageRequirements {
  allowedRegions: string[];
  preferredRegion: string;
  restrictions: string[];
  regulations: string[];
}

export class ResidencyService {
  private config = getCDNConfig();
  private rules: ResidencyRule[] = [];

  constructor() {
    this.initializeRules();
  }

  /**
   * Initialize data residency rules
   */
  private initializeRules(): void {
    // GDPR (EU)
    this.rules.push({
      id: 'gdpr-eu',
      region: 'eu-west',
      countries: ['IE', 'GB', 'FR', 'DE', 'ES', 'IT', 'NL', 'BE', 'PT', 'AT', 'SE', 'DK', 'FI', 'NO', 'PL', 'CZ', 'GR', 'HU', 'RO'],
      dataTypes: ['personal', 'financial', 'health', 'biometric'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: false, // Requires adequacy decision or safeguards
        transferWhitelist: ['eu-central'], // Within EU
      },
      regulation: 'GDPR',
      priority: 10,
    });

    // GDPR (EU Central)
    this.rules.push({
      id: 'gdpr-eu-central',
      region: 'eu-central',
      countries: ['DE', 'AT', 'CH', 'PL', 'CZ'],
      dataTypes: ['personal', 'financial', 'health', 'biometric'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: false,
        transferWhitelist: ['eu-west'],
      },
      regulation: 'GDPR',
      priority: 10,
    });

    // CCPA (California)
    this.rules.push({
      id: 'ccpa-us',
      region: 'us-west',
      countries: ['US'],
      dataTypes: ['personal', 'financial'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: true,
        transferWhitelist: ['us-east'], // Within US
      },
      regulation: 'CCPA',
      priority: 8,
    });

    // LGPD (Brazil)
    this.rules.push({
      id: 'lgpd-br',
      region: 'sa-east',
      countries: ['BR'],
      dataTypes: ['personal', 'sensitive'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: false, // Requires consent or adequacy
        transferWhitelist: [],
      },
      regulation: 'LGPD',
      priority: 9,
    });

    // PIPEDA (Canada)
    this.rules.push({
      id: 'pipeda-ca',
      region: 'us-east',
      countries: ['CA'],
      dataTypes: ['personal', 'financial'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: true,
        transferWhitelist: ['us-west'], // US-Canada data sharing
      },
      regulation: 'PIPEDA',
      priority: 7,
    });

    // PDPA (Singapore)
    this.rules.push({
      id: 'pdpa-sg',
      region: 'asia-southeast',
      countries: ['SG', 'MY'],
      dataTypes: ['personal'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: true,
        transferWhitelist: ['asia-northeast'], // Within Asia
      },
      regulation: 'PDPA',
      priority: 7,
    });

    // General Asia rules
    this.rules.push({
      id: 'general-asia',
      region: 'asia-northeast',
      countries: ['JP', 'KR', 'TW'],
      dataTypes: ['personal'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: true,
        transferWhitelist: ['asia-southeast'],
      },
      regulation: 'OTHER',
      priority: 5,
    });

    // General US rules
    this.rules.push({
      id: 'general-us',
      region: 'us-east',
      countries: ['US'],
      dataTypes: ['personal'],
      restrictions: {
        canStore: true,
        canProcess: true,
        canTransfer: true,
        transferWhitelist: ['us-west'],
      },
      regulation: 'OTHER',
      priority: 5,
    });
  }

  /**
   * Check if data can be stored in region
   */
  canStoreData(
    userCountry: string,
    region: string,
    dataType: string
  ): ResidencyCheck {
    const applicableRules = this.getApplicableRules(userCountry, dataType);

    if (applicableRules.length === 0) {
      // No specific rules - allow storage
      return {
        allowed: true,
        regulations: [],
      };
    }

    // Check most restrictive rule first
    const sortedRules = applicableRules.sort((a, b) => b.priority - a.priority);

    for (const rule of sortedRules) {
      if (rule.region === region && rule.restrictions.canStore) {
        return {
          allowed: true,
          regulations: [rule.regulation],
        };
      }
    }

    // Suggest alternative region
    const preferredRule = sortedRules[0];
    return {
      allowed: false,
      reason: `Data from ${userCountry} must be stored in ${preferredRule.region} due to ${preferredRule.regulation}`,
      suggestedRegion: preferredRule.region,
      regulations: sortedRules.map((r) => r.regulation),
    };
  }

  /**
   * Check if data can be transferred between regions
   */
  canTransferData(request: DataTransferRequest): ResidencyCheck {
    const applicableRules = this.getApplicableRules(
      request.userCountry,
      request.dataType
    );

    if (applicableRules.length === 0) {
      // No specific rules - allow transfer
      return {
        allowed: true,
        regulations: [],
      };
    }

    // Check most restrictive rule
    const sortedRules = applicableRules.sort((a, b) => b.priority - a.priority);

    for (const rule of sortedRules) {
      if (rule.region !== request.sourceRegion) continue;

      if (!rule.restrictions.canTransfer) {
        return {
          allowed: false,
          reason: `Data transfer not allowed under ${rule.regulation}`,
          regulations: [rule.regulation],
        };
      }

      // Check whitelist
      if (
        rule.restrictions.transferWhitelist &&
        rule.restrictions.transferWhitelist.length > 0
      ) {
        if (
          !rule.restrictions.transferWhitelist.includes(request.destinationRegion)
        ) {
          return {
            allowed: false,
            reason: `Transfer to ${request.destinationRegion} not in whitelist under ${rule.regulation}`,
            suggestedRegion: rule.restrictions.transferWhitelist[0],
            regulations: [rule.regulation],
          };
        }
      }
    }

    return {
      allowed: true,
      regulations: sortedRules.map((r) => r.regulation),
    };
  }

  /**
   * Get storage requirements for user
   */
  async getStorageRequirements(
    userId: string,
    clientIp: string,
    dataType: string
  ): Promise<DataStorageRequirements> {
    // Get user country
    const geoData = await geoipService.lookup(clientIp);
    const userCountry = geoData?.countryCode || 'US';

    // Get applicable rules
    const applicableRules = this.getApplicableRules(userCountry, dataType);

    if (applicableRules.length === 0) {
      // No rules - use nearest region
      const nearestRegion = this.config.regions.find((r) =>
        r.countries.includes(userCountry)
      );

      return {
        allowedRegions: this.config.regions.map((r) => r.id),
        preferredRegion: nearestRegion?.id || 'us-east',
        restrictions: [],
        regulations: [],
      };
    }

    // Get most restrictive rule
    const sortedRules = applicableRules.sort((a, b) => b.priority - a.priority);
    const primaryRule = sortedRules[0];

    // Allowed regions: primary + whitelist
    const allowedRegions = [
      primaryRule.region,
      ...(primaryRule.restrictions.transferWhitelist || []),
    ];

    return {
      allowedRegions,
      preferredRegion: primaryRule.region,
      restrictions: this.formatRestrictions(primaryRule),
      regulations: sortedRules.map((r) => r.regulation),
    };
  }

  /**
   * Get applicable rules for country and data type
   */
  private getApplicableRules(
    country: string,
    dataType: string
  ): ResidencyRule[] {
    return this.rules.filter(
      (rule) =>
        rule.countries.includes(country) && rule.dataTypes.includes(dataType)
    );
  }

  /**
   * Format restrictions as human-readable strings
   */
  private formatRestrictions(rule: ResidencyRule): string[] {
    const restrictions: string[] = [];

    if (!rule.restrictions.canStore) {
      restrictions.push('Cannot store data in this region');
    }

    if (!rule.restrictions.canProcess) {
      restrictions.push('Cannot process data in this region');
    }

    if (!rule.restrictions.canTransfer) {
      restrictions.push('Cannot transfer data to other regions');
    } else if (
      rule.restrictions.transferWhitelist &&
      rule.restrictions.transferWhitelist.length > 0
    ) {
      restrictions.push(
        `Can only transfer to: ${rule.restrictions.transferWhitelist.join(', ')}`
      );
    }

    return restrictions;
  }

  /**
   * Get all residency rules
   */
  getAllRules(): ResidencyRule[] {
    return [...this.rules];
  }

  /**
   * Get rules by regulation
   */
  getRulesByRegulation(regulation: ResidencyRule['regulation']): ResidencyRule[] {
    return this.rules.filter((rule) => rule.regulation === regulation);
  }

  /**
   * Get rules by region
   */
  getRulesByRegion(regionId: string): ResidencyRule[] {
    return this.rules.filter((rule) => rule.region === regionId);
  }

  /**
   * Add custom rule
   */
  addRule(rule: ResidencyRule): void {
    this.rules.push(rule);
  }

  /**
   * Remove rule
   */
  removeRule(ruleId: string): boolean {
    const index = this.rules.findIndex((r) => r.id === ruleId);
    if (index !== -1) {
      this.rules.splice(index, 1);
      return true;
    }
    return false;
  }

  /**
   * Update rule
   */
  updateRule(ruleId: string, updates: Partial<ResidencyRule>): boolean {
    const rule = this.rules.find((r) => r.id === ruleId);
    if (rule) {
      Object.assign(rule, updates);
      return true;
    }
    return false;
  }

  /**
   * Validate region compliance
   */
  async validateCompliance(
    userId: string,
    clientIp: string,
    proposedRegion: string,
    dataType: string
  ): Promise<{
    isCompliant: boolean;
    violations: string[];
    recommendations: string[];
  }> {
    const geoData = await geoipService.lookup(clientIp);
    const userCountry = geoData?.countryCode || 'US';

    const violations: string[] = [];
    const recommendations: string[] = [];

    // Check storage
    const storageCheck = this.canStoreData(userCountry, proposedRegion, dataType);
    if (!storageCheck.allowed) {
      violations.push(storageCheck.reason || 'Storage not allowed');
      if (storageCheck.suggestedRegion) {
        recommendations.push(
          `Use ${storageCheck.suggestedRegion} instead of ${proposedRegion}`
        );
      }
    }

    // Get requirements
    const requirements = await this.getStorageRequirements(
      userId,
      clientIp,
      dataType
    );
    if (!requirements.allowedRegions.includes(proposedRegion)) {
      violations.push(
        `Region ${proposedRegion} not in allowed list: ${requirements.allowedRegions.join(', ')}`
      );
      recommendations.push(`Use ${requirements.preferredRegion} instead`);
    }

    return {
      isCompliant: violations.length === 0,
      violations,
      recommendations,
    };
  }
}

export const residencyService = new ResidencyService();
