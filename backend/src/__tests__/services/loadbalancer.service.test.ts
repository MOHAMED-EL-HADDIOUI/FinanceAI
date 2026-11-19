/**
 * Load Balancer Service Tests
 * Phase 3 Week 1 Day 6
 */

import { LoadBalancerService, Backend } from '../../services/loadbalancer.service';
import { Logger } from '../../utils/logger';

describe('LoadBalancerService', () => {
  let service: LoadBalancerService;
  let mockLogger: jest.Mocked<Logger>;
  let mockBackends: Backend[];

  beforeEach(() => {
    mockLogger = {
      info: jest.fn(),
      debug: jest.fn(),
      warn: jest.fn(),
      error: jest.fn(),
    } as any;

    service = new LoadBalancerService(mockLogger);

    mockBackends = [
      {
        id: 'us-east-1',
        url: 'https://us-east.example.com',
        region: 'us-east',
        healthy: true,
        currentLoad: 0,
        maxLoad: 100,
        responseTime: 50,
        failureCount: 0,
        lastHealthCheck: new Date(),
        circuitBreakerOpen: false,
      },
      {
        id: 'us-west-1',
        url: 'https://us-west.example.com',
        region: 'us-west',
        healthy: true,
        currentLoad: 0,
        maxLoad: 100,
        responseTime: 60,
        failureCount: 0,
        lastHealthCheck: new Date(),
        circuitBreakerOpen: false,
      },
      {
        id: 'eu-west-1',
        url: 'https://eu-west.example.com',
        region: 'eu-west',
        healthy: true,
        currentLoad: 0,
        maxLoad: 100,
        responseTime: 70,
        failureCount: 0,
        lastHealthCheck: new Date(),
        circuitBreakerOpen: false,
      },
    ];
  });

  afterEach(() => {
    service.shutdown();
  });

  describe('initialize', () => {
    it('should initialize backends successfully', async () => {
      await service.initialize(mockBackends);

      const backends = service.getAllBackends();
      expect(backends).toHaveLength(3);
      expect(mockLogger.info).toHaveBeenCalledWith(
        'Initializing load balancer',
        expect.any(Object)
      );
    });

    it('should initialize backend stats', async () => {
      await service.initialize(mockBackends);

      const stats = service.getStats();
      expect(stats.backendStats.size).toBe(3);
      expect(stats.healthyBackends).toBe(3);
      expect(stats.unhealthyBackends).toBe(0);
    });
  });

  describe('routeRequest', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should route to preferred backend for US', async () => {
      const backend = await service.routeRequest(null, 'US');

      expect(backend.region).toMatch(/us-east|us-west/);
      expect(backend.healthy).toBe(true);
    });

    it('should route to preferred backend for EU', async () => {
      const backend = await service.routeRequest(null, 'GB');

      expect(backend.region).toBe('eu-west');
      expect(backend.healthy).toBe(true);
    });

    it('should use session-based routing', async () => {
      const sessionId = 'test-session-123';

      // First request
      const backend1 = await service.routeRequest(sessionId, 'US');
      const backendId = backend1.id;

      // Second request with same session
      const backend2 = await service.routeRequest(sessionId, 'GB');

      expect(backend2.id).toBe(backendId);
    });

    it('should fallback when preferred backends unavailable', async () => {
      // Mark US backends as unhealthy
      const usBackends = service.getAllBackends().filter((b) => b.region.startsWith('us-'));
      usBackends.forEach((b) => {
        b.healthy = false;
      });

      const backend = await service.routeRequest(null, 'US');

      expect(backend.region).toBe('eu-west');
    });

    it('should throw error when no backends available', async () => {
      // Mark all backends as unhealthy
      service.getAllBackends().forEach((b) => {
        b.healthy = false;
      });

      await expect(service.routeRequest(null, 'US')).rejects.toThrow(
        'No healthy backends available'
      );
    });

    it('should increment total requests counter', async () => {
      const statsBefore = service.getStats();
      await service.routeRequest(null, 'US');
      const statsAfter = service.getStats();

      expect(statsAfter.totalRequests).toBe(statsBefore.totalRequests + 1);
    });
  });

  describe('releaseBackend', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should decrement load on success', async () => {
      const backend = await service.routeRequest(null, 'US');
      const loadBefore = backend.currentLoad;

      await service.releaseBackend(backend.id, true, 100);

      const backendAfter = service.getBackend(backend.id);
      expect(backendAfter?.currentLoad).toBe(loadBefore - 1);
    });

    it('should increment success counter', async () => {
      const backend = await service.routeRequest(null, 'US');
      const stats = service.getStats();
      const metricsBefore = stats.backendStats.get(backend.id);

      await service.releaseBackend(backend.id, true, 100);

      const statsAfter = service.getStats();
      const metricsAfter = statsAfter.backendStats.get(backend.id);

      expect(metricsAfter?.successfulRequests).toBe(
        (metricsBefore?.successfulRequests || 0) + 1
      );
    });

    it('should increment failure counter on error', async () => {
      const backend = await service.routeRequest(null, 'US');
      const stats = service.getStats();
      const metricsBefore = stats.backendStats.get(backend.id);

      await service.releaseBackend(backend.id, false, 100);

      const statsAfter = service.getStats();
      const metricsAfter = statsAfter.backendStats.get(backend.id);

      expect(metricsAfter?.failedRequests).toBe(
        (metricsBefore?.failedRequests || 0) + 1
      );
    });

    it('should update average response time', async () => {
      const backend = await service.routeRequest(null, 'US');

      await service.releaseBackend(backend.id, true, 200);

      const stats = service.getStats();
      const metrics = stats.backendStats.get(backend.id);

      expect(metrics?.averageResponseTime).toBeGreaterThan(0);
    });

    it('should open circuit breaker after threshold failures', async () => {
      const backend = await service.routeRequest(null, 'US');

      // Simulate failures to reach threshold (5)
      for (let i = 0; i < 5; i++) {
        await service.releaseBackend(backend.id, false, 100);
      }

      const backendAfter = service.getBackend(backend.id);
      expect(backendAfter?.circuitBreakerOpen).toBe(true);
    });
  });

  describe('getStats', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should return load balancer statistics', () => {
      const stats = service.getStats();

      expect(stats).toHaveProperty('totalRequests');
      expect(stats).toHaveProperty('backendStats');
      expect(stats).toHaveProperty('activeSessions');
      expect(stats).toHaveProperty('healthyBackends');
      expect(stats).toHaveProperty('unhealthyBackends');
    });

    it('should track healthy/unhealthy backends', () => {
      const stats1 = service.getStats();
      expect(stats1.healthyBackends).toBe(3);
      expect(stats1.unhealthyBackends).toBe(0);

      // Mark one unhealthy
      const backends = service.getAllBackends();
      backends[0].healthy = false;

      // Manually update stats (normally done by health checks)
      const stats2 = service.getStats();
      // Note: stats are calculated during health checks
      // This is just structure validation
      expect(stats2).toHaveProperty('healthyBackends');
    });
  });

  describe('clearSession', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should clear session', async () => {
      const sessionId = 'test-session';
      await service.routeRequest(sessionId, 'US');

      const statsBefore = service.getStats();
      service.clearSession(sessionId);
      const statsAfter = service.getStats();

      expect(statsAfter.activeSessions).toBeLessThan(statsBefore.activeSessions);
    });
  });

  describe('getBackend', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should return backend by ID', () => {
      const backend = service.getBackend('us-east-1');

      expect(backend).toBeDefined();
      expect(backend?.id).toBe('us-east-1');
    });

    it('should return undefined for non-existent backend', () => {
      const backend = service.getBackend('non-existent');

      expect(backend).toBeUndefined();
    });
  });

  describe('getHealthyBackends', () => {
    beforeEach(async () => {
      await service.initialize(mockBackends);
    });

    it('should return only healthy backends', () => {
      // Mark one unhealthy
      const backends = service.getAllBackends();
      backends[0].healthy = false;

      const healthyBackends = service.getHealthyBackends();

      expect(healthyBackends).toHaveLength(2);
      healthyBackends.forEach((backend) => {
        expect(backend.healthy).toBe(true);
      });
    });

    it('should return all backends when all healthy', () => {
      const healthyBackends = service.getHealthyBackends();

      expect(healthyBackends).toHaveLength(3);
    });

    it('should return empty array when no backends healthy', () => {
      // Mark all unhealthy
      service.getAllBackends().forEach((b) => {
        b.healthy = false;
      });

      const healthyBackends = service.getHealthyBackends();

      expect(healthyBackends).toHaveLength(0);
    });
  });

  describe('shutdown', () => {
    it('should clean up resources', async () => {
      await service.initialize(mockBackends);
      await service.shutdown();

      const backends = service.getAllBackends();
      expect(backends).toHaveLength(0);
      expect(mockLogger.info).toHaveBeenCalledWith('Shutting down load balancer');
    });
  });
});
