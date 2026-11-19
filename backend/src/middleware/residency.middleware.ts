/**
 * Residency Middleware for Data Protection Compliance
 * Phase 3 Week 1 Day 3
 */

import { Request, Response, NextFunction } from 'express';
import { residencyService } from '../services/residency.service';
import { complianceService } from '../services/compliance.service';

/**
 * Extended Request type with residency info
 */
export interface ResidencyRequest extends Request {
  residency?: {
    userCountry: string;
    allowedRegions: string[];
    preferredRegion: string;
    restrictions: string[];
    regulations: string[];
  };
}

/**
 * Enforce data residency for storage operations
 */
export async function enforceResidency(
  req: ResidencyRequest,
  res: Response,
  next: NextFunction
): Promise<void> {
  try {
    const userId = (req as any).user?.id;
    if (!userId) {
      res.status(401).json({
        success: false,
        error: 'Authentication required for residency check',
      });
      return;
    }

    const clientIp =
      (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
      req.socket.remoteAddress ||
      '';

    // Determine data type from request
    const dataType = req.body.dataType || 'personal'; // Default to personal data

    // Get storage requirements
    const requirements = await residencyService.getStorageRequirements(
      userId,
      clientIp,
      dataType
    );

    // Check if proposed region (if any) is allowed
    const proposedRegion = req.body.region || req.query.region;
    if (proposedRegion && !requirements.allowedRegions.includes(proposedRegion as string)) {
      complianceService.logDataStorage(
        userId,
        req.path,
        proposedRegion as string,
        dataType,
        'denied',
        `Region not in allowed list: ${requirements.allowedRegions.join(', ')}`,
        {
          userEmail: (req as any).user?.email,
          regulation: requirements.regulations[0],
        }
      );

      res.status(403).json({
        success: false,
        error: 'Data residency violation',
        details: {
          proposedRegion,
          allowedRegions: requirements.allowedRegions,
          preferredRegion: requirements.preferredRegion,
          regulations: requirements.regulations,
        },
      });
      return;
    }

    // Attach residency info to request
    req.residency = {
      userCountry: (req as any).clientCountry || 'US',
      allowedRegions: requirements.allowedRegions,
      preferredRegion: requirements.preferredRegion,
      restrictions: requirements.restrictions,
      regulations: requirements.regulations,
    };

    // Log compliant storage
    if (proposedRegion) {
      complianceService.logDataStorage(
        userId,
        req.path,
        proposedRegion as string,
        dataType,
        'allowed',
        undefined,
        {
          userEmail: (req as any).user?.email,
          regulation: requirements.regulations[0],
        }
      );
    }

    next();
  } catch (error) {
    console.error('Residency middleware error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to check data residency',
    });
  }
}

/**
 * Check data transfer compliance
 */
export async function checkDataTransfer(
  req: Request,
  res: Response,
  next: NextFunction
): Promise<void> {
  try {
    const userId = (req as any).user?.id;
    if (!userId) {
      res.status(401).json({
        success: false,
        error: 'Authentication required for transfer check',
      });
      return;
    }

    const { sourceRegion, destinationRegion, dataType } = req.body;

    if (!sourceRegion || !destinationRegion || !dataType) {
      res.status(400).json({
        success: false,
        error: 'Missing required fields: sourceRegion, destinationRegion, dataType',
      });
      return;
    }

    const clientIp =
      (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
      req.socket.remoteAddress ||
      '';

    // Get user country (simplified - in production, use user profile)
    const userCountry = (req as any).clientCountry || 'US';

    // Check if transfer is allowed
    const transferCheck = residencyService.canTransferData({
      dataType,
      sourceRegion,
      destinationRegion,
      userId,
      userCountry,
    });

    // Log transfer attempt
    complianceService.logDataTransfer(
      userId,
      req.path,
      sourceRegion,
      destinationRegion,
      dataType,
      transferCheck.allowed ? 'allowed' : 'denied',
      transferCheck.reason,
      {
        userEmail: (req as any).user?.email,
        regulation: transferCheck.regulations[0],
      }
    );

    if (!transferCheck.allowed) {
      res.status(403).json({
        success: false,
        error: 'Data transfer not allowed',
        details: {
          reason: transferCheck.reason,
          suggestedRegion: transferCheck.suggestedRegion,
          regulations: transferCheck.regulations,
        },
      });
      return;
    }

    next();
  } catch (error) {
    console.error('Transfer check middleware error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to check data transfer',
    });
  }
}

/**
 * Require user consent
 */
export function requireConsent(purpose: string, dataType: string) {
  return async (req: Request, res: Response, next: NextFunction): Promise<void> => {
    try {
      const userId = (req as any).user?.id;
      if (!userId) {
        res.status(401).json({
          success: false,
          error: 'Authentication required for consent check',
        });
        return;
      }

      // Check if user has active consent
      const hasConsent = complianceService.hasConsent(userId, purpose, dataType);

      if (!hasConsent) {
        res.status(403).json({
          success: false,
          error: 'User consent required',
          details: {
            purpose,
            dataType,
            message: 'Please grant consent before proceeding',
          },
        });
        return;
      }

      next();
    } catch (error) {
      console.error('Consent check middleware error:', error);
      res.status(500).json({
        success: false,
        error: 'Failed to check user consent',
      });
    }
  };
}

/**
 * Log data access
 */
export function logDataAccess(
  req: Request,
  res: Response,
  next: NextFunction
): void {
  try {
    const userId = (req as any).user?.id;
    if (!userId) {
      return next();
    }

    const clientIp =
      (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
      req.socket.remoteAddress ||
      '';

    // Log access
    complianceService.logDataAccess(
      userId,
      req.path,
      (req as any).cdnRegion?.id || 'unknown',
      {
        userEmail: (req as any).user?.email,
        userCountry: (req as any).clientCountry,
        dataType: req.body.dataType,
        ipAddress: clientIp,
        userAgent: req.headers['user-agent'],
      }
    );

    next();
  } catch (error) {
    console.error('Data access logging error:', error);
    // Don't block request on logging error
    next();
  }
}

/**
 * Validate compliance before operation
 */
export async function validateCompliance(
  req: Request,
  res: Response,
  next: NextFunction
): Promise<void> {
  try {
    const userId = (req as any).user?.id;
    if (!userId) {
      res.status(401).json({
        success: false,
        error: 'Authentication required for compliance validation',
      });
      return;
    }

    const clientIp =
      (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
      req.socket.remoteAddress ||
      '';

    const { region, dataType = 'personal' } = req.body;

    if (!region) {
      res.status(400).json({
        success: false,
        error: 'Region is required for compliance validation',
      });
      return;
    }

    // Validate compliance
    const validation = await residencyService.validateCompliance(
      userId,
      clientIp,
      region,
      dataType
    );

    if (!validation.isCompliant) {
      // Log violation
      complianceService.logEvent({
        type: 'policy_violation',
        userId,
        action: req.method,
        resource: req.path,
        sourceRegion: region,
        dataType,
        result: 'denied',
        reason: validation.violations.join('; '),
        metadata: {
          recommendations: validation.recommendations,
        },
      });

      res.status(403).json({
        success: false,
        error: 'Compliance validation failed',
        details: {
          violations: validation.violations,
          recommendations: validation.recommendations,
        },
      });
      return;
    }

    next();
  } catch (error) {
    console.error('Compliance validation error:', error);
    res.status(500).json({
      success: false,
      error: 'Failed to validate compliance',
    });
  }
}

/**
 * Add residency headers to response
 */
export function residencyHeaders(
  req: ResidencyRequest,
  res: Response,
  next: NextFunction
): void {
  if (req.residency) {
    res.setHeader('X-Data-Region', req.residency.preferredRegion);
    res.setHeader('X-Allowed-Regions', req.residency.allowedRegions.join(','));
    res.setHeader('X-Regulations', req.residency.regulations.join(','));
  }

  next();
}
