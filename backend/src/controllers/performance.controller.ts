/**
 * Performance Controller for Latency & Cache Management
 * Phase 3 Week 1 Day 4
 */

import { Request, Response } from 'express';
import { edgeCacheService } from '../services/edge-cache.service';
import { latencyService } from '../services/latency.service';

export class PerformanceController {
  /**
   * Get cache statistics
   */
  async getCacheStats(req: Request, res: Response): Promise<void> {
    try {
      const stats = edgeCacheService.getStats();

      res.json({
        success: true,
        data: stats,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to fetch cache statistics',
      });
    }
  }

  /**
   * Get cached value
   */
  async getCacheValue(req: Request, res: Response): Promise<void> {
    try {
      const { key } = req.params;
      const { region } = req.query;

      if (!key) {
        res.status(400).json({
          success: false,
          error: 'Key is required',
        });
        return;
      }

      const value = await edgeCacheService.get(key, region as string);

      if (value === null) {
        res.status(404).json({
          success: false,
          error: 'Key not found in cache',
        });
        return;
      }

      res.json({
        success: true,
        data: { key, value },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get cache value',
      });
    }
  }

  /**
   * Set cache value
   */
  async setCacheValue(req: Request, res: Response): Promise<void> {
    try {
      const { key, value, ttl, region } = req.body;

      if (!key || value === undefined) {
        res.status(400).json({
          success: false,
          error: 'Key and value are required',
        });
        return;
      }

      await edgeCacheService.set(key, value, ttl, region);

      res.json({
        success: true,
        message: 'Value cached successfully',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to set cache value',
      });
    }
  }

  /**
   * Delete cache value
   */
  async deleteCacheValue(req: Request, res: Response): Promise<void> {
    try {
      const { key } = req.params;
      const { region } = req.query;

      if (!key) {
        res.status(400).json({
          success: false,
          error: 'Key is required',
        });
        return;
      }

      await edgeCacheService.delete(key, region as string);

      res.json({
        success: true,
        message: 'Cache value deleted',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to delete cache value',
      });
    }
  }

  /**
   * Clear cache
   */
  async clearCache(req: Request, res: Response): Promise<void> {
    try {
      await edgeCacheService.clear();

      res.json({
        success: true,
        message: 'Cache cleared successfully',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to clear cache',
      });
    }
  }

  /**
   * Reset cache statistics
   */
  async resetCacheStats(req: Request, res: Response): Promise<void> {
    try {
      edgeCacheService.resetStats();

      res.json({
        success: true,
        message: 'Cache statistics reset',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to reset cache statistics',
      });
    }
  }

  /**
   * Get cache keys
   */
  async getCacheKeys(req: Request, res: Response): Promise<void> {
    try {
      const { pattern } = req.query;
      const keys = edgeCacheService.getKeys(pattern as string);

      res.json({
        success: true,
        data: { keys, count: keys.length },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get cache keys',
      });
    }
  }

  /**
   * Check if key exists in cache
   */
  async checkCacheKey(req: Request, res: Response): Promise<void> {
    try {
      const { key } = req.params;

      if (!key) {
        res.status(400).json({
          success: false,
          error: 'Key is required',
        });
        return;
      }

      const exists = await edgeCacheService.has(key);
      const ttl = exists ? await edgeCacheService.ttl(key) : -1;

      res.json({
        success: true,
        data: { exists, ttl },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to check cache key',
      });
    }
  }

  /**
   * Measure latency
   */
  async measureLatency(req: Request, res: Response): Promise<void> {
    try {
      const { sourceRegion, destinationRegion, type = 'roundtrip' } = req.body;

      if (!sourceRegion || !destinationRegion) {
        res.status(400).json({
          success: false,
          error: 'Source and destination regions are required',
        });
        return;
      }

      const measurement = await latencyService.measureLatency(
        sourceRegion,
        destinationRegion,
        type
      );

      res.json({
        success: true,
        data: measurement,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to measure latency',
      });
    }
  }

  /**
   * Get latency statistics
   */
  async getLatencyStats(req: Request, res: Response): Promise<void> {
    try {
      const { region } = req.params;

      if (region) {
        const stats = latencyService.getStats(region);

        if (!stats) {
          res.status(404).json({
            success: false,
            error: 'No statistics available for region',
          });
          return;
        }

        res.json({
          success: true,
          data: stats,
        });
      } else {
        const allStats = latencyService.getAllStats();

        res.json({
          success: true,
          data: Object.fromEntries(allStats),
        });
      }
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get latency statistics',
      });
    }
  }

  /**
   * Get latency measurements
   */
  async getLatencyMeasurements(req: Request, res: Response): Promise<void> {
    try {
      const { region } = req.params;
      const { limit } = req.query;

      if (!region) {
        res.status(400).json({
          success: false,
          error: 'Region is required',
        });
        return;
      }

      const measurements = latencyService.getMeasurements(
        region,
        limit ? parseInt(limit as string) : undefined
      );

      res.json({
        success: true,
        data: measurements,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get latency measurements',
      });
    }
  }

  /**
   * Get latency alerts
   */
  async getLatencyAlerts(req: Request, res: Response): Promise<void> {
    try {
      const { severity, limit } = req.query;

      const alerts = latencyService.getAlerts(
        severity as any,
        limit ? parseInt(limit as string) : undefined
      );

      res.json({
        success: true,
        data: alerts,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get latency alerts',
      });
    }
  }

  /**
   * Update latency thresholds
   */
  async updateLatencyThresholds(req: Request, res: Response): Promise<void> {
    try {
      const { warning, critical, consecutiveFailures } = req.body;

      latencyService.updateThresholds({
        warning,
        critical,
        consecutiveFailures,
      });

      res.json({
        success: true,
        message: 'Latency thresholds updated',
        data: latencyService.getThresholds(),
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to update latency thresholds',
      });
    }
  }

  /**
   * Get latency thresholds
   */
  async getLatencyThresholds(req: Request, res: Response): Promise<void> {
    try {
      const thresholds = latencyService.getThresholds();

      res.json({
        success: true,
        data: thresholds,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get latency thresholds',
      });
    }
  }

  /**
   * Get latency summary
   */
  async getLatencySummary(req: Request, res: Response): Promise<void> {
    try {
      const summary = latencyService.getSummary();

      res.json({
        success: true,
        data: summary,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get latency summary',
      });
    }
  }

  /**
   * Clear old latency data
   */
  async clearOldLatencyData(req: Request, res: Response): Promise<void> {
    try {
      const { olderThanDays = 7 } = req.body;
      const olderThan = new Date(Date.now() - olderThanDays * 24 * 60 * 60 * 1000);

      const measurementsCleared = latencyService.clearOldMeasurements(olderThan);
      const alertsCleared = latencyService.clearOldAlerts(olderThan);

      res.json({
        success: true,
        message: 'Old latency data cleared',
        data: {
          measurementsCleared,
          alertsCleared,
          olderThan,
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to clear old latency data',
      });
    }
  }

  /**
   * Get performance dashboard data
   */
  async getDashboard(req: Request, res: Response): Promise<void> {
    try {
      // Cache stats
      const cacheStats = edgeCacheService.getStats();

      // Latency stats
      const latencyStats = latencyService.getAllStats();
      const latencySummary = latencyService.getSummary();
      const latencyAlerts = latencyService.getAlerts('critical', 10);

      res.json({
        success: true,
        data: {
          cache: {
            stats: cacheStats,
            memoryUsage: cacheStats.memory.totalSize,
            hitRate: cacheStats.overall.overallHitRate,
          },
          latency: {
            stats: Object.fromEntries(latencyStats),
            summary: latencySummary,
            recentAlerts: latencyAlerts,
          },
          timestamp: new Date(),
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get performance dashboard',
      });
    }
  }

  /**
   * Get performance health
   */
  async getHealth(req: Request, res: Response): Promise<void> {
    try {
      const cacheStats = edgeCacheService.getStats();
      const latencySummary = latencyService.getSummary();
      const criticalAlerts = latencyService.getAlerts('critical');

      const health = {
        cache: {
          healthy: cacheStats.overall.overallHitRate > 0.5,
          hitRate: cacheStats.overall.overallHitRate,
          memoryUsage: cacheStats.memory.totalSize / (100 * 1024 * 1024), // % of 100MB
        },
        latency: {
          healthy: criticalAlerts.length === 0 && latencySummary.avgLatency < 200,
          avgLatency: latencySummary.avgLatency,
          criticalAlerts: criticalAlerts.length,
        },
        overall: {
          healthy:
            cacheStats.overall.overallHitRate > 0.5 &&
            criticalAlerts.length === 0 &&
            latencySummary.avgLatency < 200,
          status:
            criticalAlerts.length > 0
              ? 'degraded'
              : latencySummary.avgLatency > 200
              ? 'slow'
              : 'healthy',
        },
      };

      res.json({
        success: true,
        data: health,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get performance health',
      });
    }
  }
}

export const performanceController = new PerformanceController();
