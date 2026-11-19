/**
 * CDN Controller for Multi-Region Management
 * Phase 3 Week 1 Day 2
 */

import { Request, Response } from 'express';
import { cdnService } from '../services/cdn.service';
import { routingService } from '../services/routing.service';
import { healthCheckService } from '../services/healthcheck.service';
import { getCDNConfig } from '../config/cdn.config';
import { geoipService } from '../utils/geoip';

export class CDNController {
  /**
   * Get CDN configuration
   */
  async getConfig(req: Request, res: Response): Promise<void> {
    try {
      const config = getCDNConfig();

      res.json({
        success: true,
        data: {
          provider: config.provider,
          regions: config.regions.map((r) => ({
            id: r.id,
            name: r.name,
            code: r.code,
            endpoint: r.endpoint,
            countries: r.countries,
            isActive: r.isActive,
          })),
          routing: {
            strategy: config.routing.strategy,
            healthCheckEnabled: config.routing.healthCheck.enabled,
            fallbackRegion: config.routing.fallback.region,
          },
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch CDN configuration',
      });
    }
  }

  /**
   * Upload asset to CDN
   */
  async uploadAsset(req: Request, res: Response): Promise<void> {
    try {
      const { path, contentType, region } = req.body;
      const file = req.file;

      if (!file || !path || !contentType) {
        res.status(400).json({
          success: false,
          error: 'Missing required fields: file, path, contentType',
        });
        return;
      }

      const result = await cdnService.uploadAsset({
        path,
        buffer: file.buffer,
        contentType,
        region,
      });

      res.json({
        success: true,
        data: result,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to upload asset',
      });
    }
  }

  /**
   * Generate CDN URL
   */
  async generateUrl(req: Request, res: Response): Promise<void> {
    try {
      const { path, region, signed, expiresIn } = req.body;

      if (!path) {
        res.status(400).json({
          success: false,
          error: 'Missing required field: path',
        });
        return;
      }

      if (signed) {
        const result = cdnService.generateSignedUrl(path, expiresIn || 3600);
        res.json({
          success: true,
          data: result,
        });
      } else {
        const url = cdnService.generateCDNUrl(path, region);
        res.json({
          success: true,
          data: { url },
        });
      }
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to generate URL',
      });
    }
  }

  /**
   * Purge CDN cache
   */
  async purgeCache(req: Request, res: Response): Promise<void> {
    try {
      const { paths, tags, everything } = req.body;

      const success = await cdnService.purgeCache({
        paths,
        tags,
        everything,
      });

      res.json({
        success,
        message: success ? 'Cache purged successfully' : 'Failed to purge cache',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to purge cache',
      });
    }
  }

  /**
   * Get CDN statistics
   */
  async getStats(req: Request, res: Response): Promise<void> {
    try {
      const { startDate, endDate } = req.query;

      const start = startDate
        ? new Date(startDate as string)
        : new Date(Date.now() - 24 * 60 * 60 * 1000); // 24h ago
      const end = endDate ? new Date(endDate as string) : new Date();

      const stats = await cdnService.getStats(start, end);

      res.json({
        success: true,
        data: stats,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch CDN statistics',
      });
    }
  }

  /**
   * Get optimal region for client
   */
  async getOptimalRegion(req: Request, res: Response): Promise<void> {
    try {
      const clientIp =
        (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
        req.socket.remoteAddress ||
        '';

      const { strategy, preferredRegion } = req.query;

      const decision = await routingService.routeRequest(clientIp, {
        strategy: strategy as any,
        preferredRegion: preferredRegion as string,
      });

      res.json({
        success: true,
        data: {
          region: decision.region,
          reason: decision.reason,
          confidence: decision.confidence,
          latency: decision.latency,
          alternatives: decision.alternatives,
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to determine optimal region',
      });
    }
  }

  /**
   * Get routing metrics
   */
  async getRoutingMetrics(req: Request, res: Response): Promise<void> {
    try {
      const metrics = routingService.getMetrics();

      res.json({
        success: true,
        data: {
          totalRequests: metrics.totalRequests,
          routingDecisions: Object.fromEntries(metrics.routingDecisions),
          averageLatency: Object.fromEntries(metrics.averageLatency),
          failovers: metrics.failovers,
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch routing metrics',
      });
    }
  }

  /**
   * Reset routing metrics
   */
  async resetMetrics(req: Request, res: Response): Promise<void> {
    try {
      routingService.resetMetrics();

      res.json({
        success: true,
        message: 'Routing metrics reset successfully',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to reset metrics',
      });
    }
  }

  /**
   * Get region health status
   */
  async getRegionHealth(req: Request, res: Response): Promise<void> {
    try {
      const { regionId } = req.params;

      if (regionId) {
        const health = healthCheckService.getLatestResult(regionId);
        if (!health) {
          res.status(404).json({
            success: false,
            error: 'Region not found',
          });
          return;
        }

        res.json({
          success: true,
          data: health,
        });
      } else {
        const allHealth = healthCheckService.getAllRegionsStatus();
        res.json({
          success: true,
          data: Object.fromEntries(allHealth),
        });
      }
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch region health',
      });
    }
  }

  /**
   * Get health check history
   */
  async getHealthHistory(req: Request, res: Response): Promise<void> {
    try {
      const { regionId } = req.params;
      const { limit } = req.query;

      const history = healthCheckService.getHistory(
        regionId,
        limit ? parseInt(limit as string) : undefined
      );

      res.json({
        success: true,
        data: history,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch health history',
      });
    }
  }

  /**
   * Get health summary
   */
  async getHealthSummary(req: Request, res: Response): Promise<void> {
    try {
      const summary = healthCheckService.getHealthSummary();

      res.json({
        success: true,
        data: summary,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch health summary',
      });
    }
  }

  /**
   * Force health check
   */
  async forceHealthCheck(req: Request, res: Response): Promise<void> {
    try {
      const { regionId } = req.params;

      const result = await healthCheckService.forceCheck(regionId);

      if (!result) {
        res.status(404).json({
          success: false,
          error: 'Region not found',
        });
        return;
      }

      res.json({
        success: true,
        data: result,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to perform health check',
      });
    }
  }

  /**
   * Lookup client IP location
   */
  async lookupIP(req: Request, res: Response): Promise<void> {
    try {
      const { ip } = req.query;
      const clientIp =
        (ip as string) ||
        (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
        req.socket.remoteAddress ||
        '';

      const geoData = await geoipService.lookup(clientIp);

      if (!geoData) {
        res.status(404).json({
          success: false,
          error: 'Could not determine location for IP',
        });
        return;
      }

      res.json({
        success: true,
        data: geoData,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to lookup IP location',
      });
    }
  }

  /**
   * Get health check service status
   */
  async getServiceStatus(req: Request, res: Response): Promise<void> {
    try {
      const status = healthCheckService.getStatus();

      res.json({
        success: true,
        data: status,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch service status',
      });
    }
  }
}

export const cdnController = new CDNController();
