/**
 * Compliance Utilities for Data Protection
 * Phase 3 Week 1 Day 3
 */

/**
 * Data classification levels
 */
export enum DataClassification {
  PUBLIC = 'public',
  INTERNAL = 'internal',
  CONFIDENTIAL = 'confidential',
  RESTRICTED = 'restricted',
}

/**
 * Supported regulations
 */
export enum Regulation {
  GDPR = 'GDPR', // EU General Data Protection Regulation
  CCPA = 'CCPA', // California Consumer Privacy Act
  LGPD = 'LGPD', // Brazil Lei Geral de Proteção de Dados
  PIPEDA = 'PIPEDA', // Canada Personal Information Protection
  PDPA = 'PDPA', // Singapore Personal Data Protection Act
  HIPAA = 'HIPAA', // US Health Insurance Portability
  PCI_DSS = 'PCI_DSS', // Payment Card Industry Data Security
}

/**
 * Data retention periods by regulation
 */
export const RETENTION_PERIODS: Record<Regulation, number> = {
  [Regulation.GDPR]: 365 * 6, // 6 years (tax records)
  [Regulation.CCPA]: 365 * 2, // 2 years (business records)
  [Regulation.LGPD]: 365 * 5, // 5 years (general records)
  [Regulation.PIPEDA]: 365, // 1 year (minimum retention)
  [Regulation.PDPA]: 365 * 3, // 3 years (business purposes)
  [Regulation.HIPAA]: 365 * 6, // 6 years (medical records)
  [Regulation.PCI_DSS]: 365, // 1 year (transaction logs)
};

/**
 * Check if data should be deleted (past retention period)
 */
export function shouldDelete(
  createdAt: Date,
  regulation: Regulation
): boolean {
  const retentionDays = RETENTION_PERIODS[regulation];
  const retentionMs = retentionDays * 24 * 60 * 60 * 1000;
  const deleteAt = new Date(createdAt.getTime() + retentionMs);

  return Date.now() >= deleteAt.getTime();
}

/**
 * Calculate deletion date
 */
export function getDeletionDate(
  createdAt: Date,
  regulation: Regulation
): Date {
  const retentionDays = RETENTION_PERIODS[regulation];
  const retentionMs = retentionDays * 24 * 60 * 60 * 1000;
  return new Date(createdAt.getTime() + retentionMs);
}

/**
 * Anonymize personal data
 */
export function anonymizeData<T extends Record<string, any>>(
  data: T,
  fieldsToAnonymize: (keyof T)[]
): T {
  const anonymized = { ...data };

  for (const field of fieldsToAnonymize) {
    if (anonymized[field]) {
      if (typeof anonymized[field] === 'string') {
        anonymized[field] = '[REDACTED]' as any;
      } else {
        anonymized[field] = null as any;
      }
    }
  }

  return anonymized;
}

/**
 * Pseudonymize data (reversible anonymization)
 */
export function pseudonymizeData(
  value: string,
  secret: string = process.env.PSEUDONYM_SECRET || 'default-secret'
): string {
  const crypto = require('crypto');
  return crypto.createHmac('sha256', secret).update(value).digest('hex');
}

/**
 * Mask sensitive data for display
 */
export function maskData(value: string, visibleChars: number = 4): string {
  if (!value || value.length <= visibleChars) {
    return '***';
  }

  const masked = '*'.repeat(value.length - visibleChars);
  return masked + value.slice(-visibleChars);
}

/**
 * Mask email address
 */
export function maskEmail(email: string): string {
  const [local, domain] = email.split('@');
  if (!local || !domain) return '***@***.com';

  const maskedLocal =
    local.length > 2 ? local[0] + '***' + local[local.length - 1] : '***';
  const [domainName, tld] = domain.split('.');
  const maskedDomain = domainName.length > 2 ? domainName[0] + '***' : '***';

  return `${maskedLocal}@${maskedDomain}.${tld}`;
}

/**
 * Mask phone number
 */
export function maskPhone(phone: string): string {
  // Remove non-digits
  const digits = phone.replace(/\D/g, '');
  if (digits.length < 4) return '***';

  const masked = '*'.repeat(digits.length - 4);
  return masked + digits.slice(-4);
}

/**
 * Validate consent expiration
 */
export function isConsentExpired(
  grantedAt: Date,
  expiresAt?: Date
): boolean {
  if (!expiresAt) return false; // No expiration
  return Date.now() >= expiresAt.getTime();
}

/**
 * Calculate consent expiration date
 */
export function getConsentExpiration(
  grantedAt: Date,
  durationDays: number
): Date {
  return new Date(grantedAt.getTime() + durationDays * 24 * 60 * 60 * 1000);
}

/**
 * Check if regulation applies to country
 */
export function getApplicableRegulations(countryCode: string): Regulation[] {
  const regulations: Regulation[] = [];

  // GDPR (EU countries)
  const gdprCountries = [
    'AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR',
    'DE', 'GR', 'HU', 'IE', 'IT', 'LV', 'LT', 'LU', 'MT', 'NL',
    'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'GB', 'IS', 'LI', 'NO',
  ];
  if (gdprCountries.includes(countryCode)) {
    regulations.push(Regulation.GDPR);
  }

  // CCPA (California, US)
  if (countryCode === 'US') {
    regulations.push(Regulation.CCPA);
  }

  // LGPD (Brazil)
  if (countryCode === 'BR') {
    regulations.push(Regulation.LGPD);
  }

  // PIPEDA (Canada)
  if (countryCode === 'CA') {
    regulations.push(Regulation.PIPEDA);
  }

  // PDPA (Singapore)
  if (countryCode === 'SG') {
    regulations.push(Regulation.PDPA);
  }

  return regulations;
}

/**
 * Get data subject rights by regulation
 */
export function getDataSubjectRights(regulation: Regulation): string[] {
  const rights: Record<Regulation, string[]> = {
    [Regulation.GDPR]: [
      'Right to access',
      'Right to rectification',
      'Right to erasure (right to be forgotten)',
      'Right to restrict processing',
      'Right to data portability',
      'Right to object',
      'Rights related to automated decision making',
    ],
    [Regulation.CCPA]: [
      'Right to know',
      'Right to delete',
      'Right to opt-out of sale',
      'Right to non-discrimination',
    ],
    [Regulation.LGPD]: [
      'Right to access',
      'Right to correction',
      'Right to anonymization',
      'Right to data portability',
      'Right to deletion',
      'Right to information',
      'Right to revoke consent',
    ],
    [Regulation.PIPEDA]: [
      'Right to access',
      'Right to challenge accuracy',
      'Right to withdraw consent',
    ],
    [Regulation.PDPA]: [
      'Right to access',
      'Right to correction',
      'Right to data portability',
    ],
    [Regulation.HIPAA]: [
      'Right to access medical records',
      'Right to request corrections',
      'Right to accounting of disclosures',
    ],
    [Regulation.PCI_DSS]: [
      'Right to secure payment data',
      'Right to notification of breaches',
    ],
  };

  return rights[regulation] || [];
}

/**
 * Validate data classification
 */
export function isValidClassification(
  classification: string
): classification is DataClassification {
  return Object.values(DataClassification).includes(
    classification as DataClassification
  );
}

/**
 * Get minimum encryption requirement by classification
 */
export function getEncryptionRequirement(
  classification: DataClassification
): 'none' | 'at-rest' | 'in-transit' | 'both' {
  switch (classification) {
    case DataClassification.PUBLIC:
      return 'none';
    case DataClassification.INTERNAL:
      return 'in-transit';
    case DataClassification.CONFIDENTIAL:
      return 'both';
    case DataClassification.RESTRICTED:
      return 'both';
    default:
      return 'both';
  }
}

/**
 * Check if data requires consent
 */
export function requiresConsent(
  dataType: string,
  regulation: Regulation
): boolean {
  const sensitiveTypes = ['personal', 'financial', 'health', 'biometric', 'sensitive'];

  // GDPR requires consent for most personal data
  if (regulation === Regulation.GDPR) {
    return sensitiveTypes.includes(dataType);
  }

  // CCPA requires consent for sale of personal data
  if (regulation === Regulation.CCPA) {
    return dataType === 'personal';
  }

  // LGPD requires consent for sensitive personal data
  if (regulation === Regulation.LGPD) {
    return dataType === 'sensitive' || dataType === 'health';
  }

  // Default: require consent for sensitive types
  return sensitiveTypes.includes(dataType);
}

/**
 * Format compliance report
 */
export function formatComplianceReport(data: {
  period: { start: Date; end: Date };
  totalEvents: number;
  violations: number;
  warnings: number;
}): string {
  return `
Compliance Report
================
Period: ${data.period.start.toISOString()} to ${data.period.end.toISOString()}
Total Events: ${data.totalEvents}
Violations: ${data.violations}
Warnings: ${data.warnings}
Compliance Rate: ${((1 - data.violations / data.totalEvents) * 100).toFixed(2)}%
`;
}

/**
 * Export user data for portability (GDPR, CCPA, LGPD)
 */
export function exportUserData<T extends Record<string, any>>(
  userData: T,
  format: 'json' | 'csv' | 'xml' = 'json'
): string {
  if (format === 'json') {
    return JSON.stringify(userData, null, 2);
  }

  if (format === 'csv') {
    const headers = Object.keys(userData).join(',');
    const values = Object.values(userData)
      .map((v) => `"${v}"`)
      .join(',');
    return `${headers}\n${values}`;
  }

  if (format === 'xml') {
    const xmlLines = Object.entries(userData).map(
      ([key, value]) => `  <${key}>${value}</${key}>`
    );
    return `<user>\n${xmlLines.join('\n')}\n</user>`;
  }

  return JSON.stringify(userData);
}
