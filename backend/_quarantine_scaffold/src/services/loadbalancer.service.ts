/**
 * Load Balancer Service
 * Phase 3 Week 1 Day 6
 */

import { injectable } from 'tsyringe';
import { Logger } from '../utils/logger';
import {
  GEOGRAPHIC_RULES,
  HEALTH_CHECK_CONFIG,
  SESSION_CONFIG,
  FAILOVER_CONFIG,
  RATE_LIMIT_CONFIG,
  getPreferredBackends,
  getFallbackBackends,
} from '../config/loadbalancer.config';

export interface Backend {
  id: string;
  url: string;
  region: string;
  healthy: boolean;
  currentLoad: number;
  maxLoad: number;
  responseTime: number;
  failureCount: number;
  lastHealthCheck: Date;
  circuitBreakerOpen: boolean;
  circuitBreakerOpenedAt?: Date;
}

export interface BackendMetrics {
  totalRequests: number;
  successfulRequests: number;
  failedRequests: number;
  averageResponseTime: number;
  currentLoad: number;
  uptime: number;
}

export interface LoadBalancerStats {
  totalRequests: number;
  backendStats: Map<string, BackendMetrics>;
  activeSessions: number;
  healthyBackends: number;
  unhealthyBackends: number;
}

@injectable()
export class LoadBalancerService {
  private backends: Map<string, Backend> = new Map();
  private sessions: Map<string, string> = new Map(); // sessionId -> backendId
  private rateLimits: Map<string, { count: number; resetAt: Date }> = new Map();
  private healthCheckInterval: NodeJS.Timeout | null = null;
  private stats: LoadBalancerStats = {
    totalRequests: 0,
    backendStats: new Map(),
    activeSessions: 0,
    healthyBackends: 0,
    unhealthyBackends: 0,
  };

  constructor(private logger: Logger) {}

  /**
   * Initialize load balancer with backends
   */
  async initialize(backends: Backend[]): Promise<void> {
    this.logger.info('Initializing load balancer', { backendCount: backends.length });

    // Register backends
    for (const backend of backends) {
      this.backends.set(backend.id, {
        ...backend,
        healthy: true,
        currentLoad: 0,
        failureCount: 0,
        lastHealthCheck: new Date(),
        circuitBreakerOpen: false,
      });

      // Initialize stats
      this.stats.backendStats.set(backend.id, {
        totalRequests: 0,
        successfulRequests: 0,
        failedRequests: 0,
        averageResponseTime: 0,
        currentLoad: 0,
        uptime: 100,
      });
    }

    // Start health checks
    this.startHealthChecks();

    this.logger.info('Load balancer initialized successfully');
  }

  /**
   * Route request to appropriate backend
   */
  async routeRequest(
    sessionId: string | null,
    countryCode: string,
    userId?: string
  ): Promise<Backend> {
    this.stats.totalRequests++;

    // Check for existing session
    if (sessionId && SESSION_CONFIG.enabled) {
      const existingBackend = this.sessions.get(sessionId);
      if (existingBackend) {
        const backend = this.backends.get(existingBackend);
        if (backend && backend.healthy && !backend.circuitBreakerOpen) {
          this.logger.debug('Using session-based routing', { sessionId, backendId: existingBackend });
          return await this.assignBackend(backend);
        }
      }
    }

    // Get geographic preferences
    const preferredBackendIds = getPreferredBackends(countryCode);
    const fallbackBackendIds = getFallbackBackends(countryCode);

    // Try preferred backends first
    let backend = await this.selectOptimalBackend(preferredBackendIds);

    // Fall back if needed
    if (!backend) {
      this.logger.warn('No preferred backends available, using fallback', { countryCode });
      backend = await this.selectOptimalBackend(fallbackBackendIds);
    }

    // Last resort: any available backend
    if (!backend) {
      this.logger.warn('No fallback backends available, using any available backend');
      backend = await this.selectOptimalBackend(
        Array.from(this.backends.keys())
      );
    }

    if (!backend) {
      throw new Error('No healthy backends available');
    }

    // Create session if enabled
    if (sessionId && SESSION_CONFIG.enabled) {
      this.sessions.set(sessionId, backend.id);
      this.stats.activeSessions = this.sessions.size;
    }

    return await this.assignBackend(backend);
  }

  /**
   * Select optimal backend from list
   */
  private async selectOptimalBackend(backendIds: string[]): Promise<Backend | null> {
    const availableBackends = backendIds
      .map((id) => this.backends.get(id))
      .filter(
        (b): b is Backend =>
          b !== undefined &&
          b.healthy &&
          !b.circuitBreakerOpen &&
          b.currentLoad < b.maxLoad &&
          !this.isRateLimited(b.id)
      );

    if (availableBackends.length === 0) {
      return null;
    }

    // Use weighted least connections algorithm
    // Weight by: current load (40%), response time (30%), failure rate (30%)
    const scored = availableBackends.map((backend) => {
      const loadScore = 1 - backend.currentLoad / backend.maxLoad;
      const responseScore = 1 - Math.min(backend.responseTime / 1000, 1);
      const metrics = this.stats.backendStats.get(backend.id);
      const failureRate =
        metrics && metrics.totalRequests > 0
          ? metrics.failedRequests / metrics.totalRequests
          : 0;
      const reliabilityScore = 1 - failureRate;

      const totalScore =
        loadScore * 0.4 + responseScore * 0.3 + reliabilityScore * 0.3;

      return { backend, score: totalScore };
    });

    // Sort by score (descending)
    scored.sort((a, b) => b.score - a.score);

    return scored[0].backend;
  }

  /**
   * Assign backend and update metrics
   */
  private async assignBackend(backend: Backend): Promise<Backend> {
    backend.currentLoad++;
    const metrics = this.stats.backendStats.get(backend.id);
    if (metrics) {
      metrics.totalRequests++;
      metrics.currentLoad = backend.currentLoad;
    }

    this.logger.debug('Request assigned to backend', {
      backendId: backend.id,
      currentLoad: backend.currentLoad,
      maxLoad: backend.maxLoad,
    });

    return backend;
  }

  /**
   * Release backend after request completes
   */
  async releaseBackend(
    backendId: string,
    success: boolean,
    responseTime: number
  ): Promise<void> {
    const backend = this.backends.get(backendId);
    if (!backend) return;

    backend.currentLoad = Math.max(0, backend.currentLoad - 1);
    backend.responseTime = responseTime;

    const metrics = this.stats.backendStats.get(backendId);
    if (metrics) {
      metrics.currentLoad = backend.currentLoad;

      if (success) {
        metrics.successfulRequests++;
        backend.failureCount = Math.max(0, backend.failureCount - 1);
      } else {
        metrics.failedRequests++;
        backend.failureCount++;

        // Open circuit breaker if threshold exceeded
        if (
          FAILOVER_CONFIG.enabled &&
          backend.failureCount >= FAILOVER_CONFIG.circuitBreakerThreshold
        ) {
          this.openCircuitBreaker(backend);
        }
      }

      // Update average response time
      metrics.averageResponseTime =
        (metrics.averageResponseTime * (metrics.totalRequests - 1) + responseTime) /
        metrics.totalRequests;
    }

    this.logger.debug('Backend released', {
      backendId,
      success,
      responseTime,
      currentLoad: backend.currentLoad,
    });
  }

  /**
   * Open circuit breaker for backend
   */
  private openCircuitBreaker(backend: Backend): void {
    backend.circuitBreakerOpen = true;
    backend.circuitBreakerOpenedAt = new Date();

    this.logger.warn('Circuit breaker opened for backend', {
      backendId: backend.id,
      failureCount: backend.failureCount,
    });

    // Schedule auto-close
    setTimeout(() => {
      this.closeCircuitBreaker(backend);
    }, FAILOVER_CONFIG.circuitBreakerTimeout);
  }

  /**
   * Close circuit breaker for backend
   */
  private closeCircuitBreaker(backend: Backend): void {
    backend.circuitBreakerOpen = false;
    backend.circuitBreakerOpenedAt = undefined;
    backend.failureCount = 0;

    this.logger.info('Circuit breaker closed for backend', {
      backendId: backend.id,
    });
  }

  /**
   * Check if backend is rate limited
   */
  private isRateLimited(backendId: string): boolean {
    if (!RATE_LIMIT_CONFIG.enabled) return false;

    const limit = this.rateLimits.get(backendId);
    if (!limit) return false;

    const now = new Date();
    if (now > limit.resetAt) {
      this.rateLimits.delete(backendId);
      return false;
    }

    return limit.count >= RATE_LIMIT_CONFIG.maxRequests;
  }

  /**
   * Increment rate limit counter
   */
  incrementRateLimit(backendId: string): void {
    if (!RATE_LIMIT_CONFIG.enabled) return;

    const now = new Date();
    const limit = this.rateLimits.get(backendId);

    if (!limit || now > limit.resetAt) {
      this.rateLimits.set(backendId, {
        count: 1,
        resetAt: new Date(now.getTime() + RATE_LIMIT_CONFIG.windowMs),
      });
    } else {
      limit.count++;
    }
  }

  /**
   * Start health checks
   */
  private startHealthChecks(): void {
    this.healthCheckInterval = setInterval(async () => {
      await this.performHealthChecks();
    }, HEALTH_CHECK_CONFIG.interval);
  }

  /**
   * Perform health checks on all backends
   */
  private async performHealthChecks(): Promise<void> {
    const checks = Array.from(this.backends.values()).map((backend) =>
      this.checkBackendHealth(backend)
    );
    await Promise.all(checks);

    // Update stats
    this.stats.healthyBackends = Array.from(this.backends.values()).filter(
      (b) => b.healthy
    ).length;
    this.stats.unhealthyBackends = this.backends.size - this.stats.healthyBackends;
  }

  /**
   * Check health of single backend
   */
  private async checkBackendHealth(backend: Backend): Promise<void> {
    try {
      const start = Date.now();
      const response = await fetch(`${backend.url}/health`, {
        method: 'GET',
        signal: AbortSignal.timeout(HEALTH_CHECK_CONFIG.timeout),
      });

      const duration = Date.now() - start;
      const wasHealthy = backend.healthy;

      if (response.ok) {
        backend.healthy = true;
        backend.responseTime = duration;
        backend.lastHealthCheck = new Date();
        backend.failureCount = Math.max(0, backend.failureCount - 1);

        if (!wasHealthy) {
          this.logger.info('Backend recovered', { backendId: backend.id });
        }
      } else {
        throw new Error(`Health check failed with status ${response.status}`);
      }
    } catch (error) {
      backend.failureCount++;
      backend.lastHealthCheck = new Date();

      if (backend.failureCount >= HEALTH_CHECK_CONFIG.unhealthyThreshold) {
        const wasHealthy = backend.healthy;
        backend.healthy = false;

        if (wasHealthy) {
          this.logger.error('Backend marked unhealthy', {
            backendId: backend.id,
            failureCount: backend.failureCount,
            error: error instanceof Error ? error.message : 'Unknown error',
          });
        }
      }
    }
  }

  /**
   * Clear session
   */
  clearSession(sessionId: string): void {
    this.sessions.delete(sessionId);
    this.stats.activeSessions = this.sessions.size;
  }

  /**
   * Get backend by ID
   */
  getBackend(backendId: string): Backend | undefined {
    return this.backends.get(backendId);
  }

  /**
   * Get all backends
   */
  getAllBackends(): Backend[] {
    return Array.from(this.backends.values());
  }

  /**
   * Get healthy backends
   */
  getHealthyBackends(): Backend[] {
    return Array.from(this.backends.values()).filter((b) => b.healthy);
  }

  /**
   * Get load balancer statistics
   */
  getStats(): LoadBalancerStats {
    return {
      ...this.stats,
      backendStats: new Map(this.stats.backendStats),
    };
  }

  /**
   * Shutdown load balancer
   */
  async shutdown(): Promise<void> {
    this.logger.info('Shutting down load balancer');

    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
      this.healthCheckInterval = null;
    }

    this.backends.clear();
    this.sessions.clear();
    this.rateLimits.clear();

    this.logger.info('Load balancer shutdown complete');
  }
}
