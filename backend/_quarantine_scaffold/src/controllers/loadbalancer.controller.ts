/**
 * Load Balancer Controller
 * Phase 3 Week 1 Day 6
 */

import { Request, Response } from 'express';
import { injectable } from 'tsyringe';
import { LoadBalancerService } from '../services/loadbalancer.service';
import { Logger } from '../utils/logger';

@injectable()
export class LoadBalancerController {
  constructor(
    private loadBalancerService: LoadBalancerService,
    private logger: Logger
  ) {}

  /**
   * Get load balancer status
   */
  async getStatus(req: Request, res: Response): Promise<void> {
    try {
      const stats = this.loadBalancerService.getStats();
      const backends = this.loadBalancerService.getAllBackends();

      res.json({
        success: true,
        data: {
          status: 'operational',
          stats: {
            totalRequests: stats.totalRequests,
            activeSessions: stats.activeSessions,
            healthyBackends: stats.healthyBackends,
            unhealthyBackends: stats.unhealthyBackends,
          },
          backends: backends.map((backend) => ({
            id: backend.id,
            region: backend.region,
            healthy: backend.healthy,
            currentLoad: backend.currentLoad,
            maxLoad: backend.maxLoad,
            responseTime: backend.responseTime,
            circuitBreakerOpen: backend.circuitBreakerOpen,
            lastHealthCheck: backend.lastHealthCheck,
          })),
        },
      });
    } catch (error) {
      this.logger.error('Error getting load balancer status', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error retrieving load balancer status',
        },
      });
    }
  }

  /**
   * Get backend statistics
   */
  async getBackendStats(req: Request, res: Response): Promise<void> {
    try {
      const { backendId } = req.params;

      const backend = this.loadBalancerService.getBackend(backendId);
      if (!backend) {
        res.status(404).json({
          success: false,
          error: {
            code: 'BACKEND_NOT_FOUND',
            message: 'Backend not found',
          },
        });
        return;
      }

      const stats = this.loadBalancerService.getStats();
      const backendStats = stats.backendStats.get(backendId);

      res.json({
        success: true,
        data: {
          backend: {
            id: backend.id,
            url: backend.url,
            region: backend.region,
            healthy: backend.healthy,
            currentLoad: backend.currentLoad,
            maxLoad: backend.maxLoad,
            responseTime: backend.responseTime,
            failureCount: backend.failureCount,
            circuitBreakerOpen: backend.circuitBreakerOpen,
            lastHealthCheck: backend.lastHealthCheck,
          },
          metrics: backendStats || {
            totalRequests: 0,
            successfulRequests: 0,
            failedRequests: 0,
            averageResponseTime: 0,
            currentLoad: 0,
            uptime: 0,
          },
        },
      });
    } catch (error) {
      this.logger.error('Error getting backend stats', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error retrieving backend statistics',
        },
      });
    }
  }

  /**
   * Get all backends
   */
  async getBackends(req: Request, res: Response): Promise<void> {
    try {
      const backends = this.loadBalancerService.getAllBackends();
      const stats = this.loadBalancerService.getStats();

      res.json({
        success: true,
        data: {
          backends: backends.map((backend) => {
            const backendStats = stats.backendStats.get(backend.id);
            return {
              id: backend.id,
              url: backend.url,
              region: backend.region,
              healthy: backend.healthy,
              currentLoad: backend.currentLoad,
              maxLoad: backend.maxLoad,
              responseTime: backend.responseTime,
              failureCount: backend.failureCount,
              circuitBreakerOpen: backend.circuitBreakerOpen,
              lastHealthCheck: backend.lastHealthCheck,
              metrics: backendStats || {
                totalRequests: 0,
                successfulRequests: 0,
                failedRequests: 0,
                averageResponseTime: 0,
              },
            };
          }),
        },
      });
    } catch (error) {
      this.logger.error('Error getting backends', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error retrieving backends',
        },
      });
    }
  }

  /**
   * Get healthy backends
   */
  async getHealthyBackends(req: Request, res: Response): Promise<void> {
    try {
      const backends = this.loadBalancerService.getHealthyBackends();

      res.json({
        success: true,
        data: {
          count: backends.length,
          backends: backends.map((backend) => ({
            id: backend.id,
            region: backend.region,
            currentLoad: backend.currentLoad,
            maxLoad: backend.maxLoad,
            responseTime: backend.responseTime,
          })),
        },
      });
    } catch (error) {
      this.logger.error('Error getting healthy backends', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error retrieving healthy backends',
        },
      });
    }
  }

  /**
   * Get load balancer metrics
   */
  async getMetrics(req: Request, res: Response): Promise<void> {
    try {
      const stats = this.loadBalancerService.getStats();

      // Calculate aggregate metrics
      let totalResponseTime = 0;
      let totalRequests = 0;
      let totalSuccessful = 0;
      let totalFailed = 0;

      stats.backendStats.forEach((backendStats) => {
        totalResponseTime +=
          backendStats.averageResponseTime * backendStats.totalRequests;
        totalRequests += backendStats.totalRequests;
        totalSuccessful += backendStats.successfulRequests;
        totalFailed += backendStats.failedRequests;
      });

      const averageResponseTime =
        totalRequests > 0 ? totalResponseTime / totalRequests : 0;
      const successRate = totalRequests > 0 ? (totalSuccessful / totalRequests) * 100 : 0;

      res.json({
        success: true,
        data: {
          overview: {
            totalRequests: stats.totalRequests,
            activeSessions: stats.activeSessions,
            healthyBackends: stats.healthyBackends,
            unhealthyBackends: stats.unhealthyBackends,
            totalBackends: stats.healthyBackends + stats.unhealthyBackends,
          },
          performance: {
            averageResponseTime: Math.round(averageResponseTime),
            successRate: Math.round(successRate * 100) / 100,
            totalSuccessfulRequests: totalSuccessful,
            totalFailedRequests: totalFailed,
          },
          backends: Array.from(stats.backendStats.entries()).map(([id, metrics]) => ({
            id,
            totalRequests: metrics.totalRequests,
            successfulRequests: metrics.successfulRequests,
            failedRequests: metrics.failedRequests,
            averageResponseTime: Math.round(metrics.averageResponseTime),
            currentLoad: metrics.currentLoad,
            uptime: Math.round(metrics.uptime * 100) / 100,
          })),
        },
      });
    } catch (error) {
      this.logger.error('Error getting metrics', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error retrieving metrics',
        },
      });
    }
  }

  /**
   * Clear session
   */
  async clearSession(req: Request, res: Response): Promise<void> {
    try {
      const { sessionId } = req.params;

      this.loadBalancerService.clearSession(sessionId);

      res.json({
        success: true,
        data: {
          message: 'Session cleared successfully',
        },
      });
    } catch (error) {
      this.logger.error('Error clearing session', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message: 'Error clearing session',
        },
      });
    }
  }

  /**
   * Health check endpoint
   */
  async healthCheck(req: Request, res: Response): Promise<void> {
    try {
      const stats = this.loadBalancerService.getStats();
      const isHealthy = stats.healthyBackends > 0;

      res.status(isHealthy ? 200 : 503).json({
        success: isHealthy,
        data: {
          status: isHealthy ? 'healthy' : 'unhealthy',
          healthyBackends: stats.healthyBackends,
          totalBackends: stats.healthyBackends + stats.unhealthyBackends,
          timestamp: new Date().toISOString(),
        },
      });
    } catch (error) {
      this.logger.error('Health check error', {
        error: error instanceof Error ? error.message : 'Unknown error',
      });

      res.status(503).json({
        success: false,
        error: {
          code: 'HEALTH_CHECK_FAILED',
          message: 'Health check failed',
        },
      });
    }
  }
}
