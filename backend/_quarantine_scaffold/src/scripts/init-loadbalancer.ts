/**
 * Initialize Load Balancer Script
 * Phase 3 Week 1 Day 6
 */

import 'reflect-metadata';
import { container } from 'tsyringe';
import { LoadBalancerService, Backend } from '../services/loadbalancer.service';
import { Logger } from '../utils/logger';

/**
 * Default backend configuration
 */
const DEFAULT_BACKENDS: Backend[] = [
  {
    id: 'us-east-1',
    url: process.env.BACKEND_US_EAST || 'http://localhost:3001',
    region: 'us-east',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'us-west-1',
    url: process.env.BACKEND_US_WEST || 'http://localhost:3002',
    region: 'us-west',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'eu-west-1',
    url: process.env.BACKEND_EU_WEST || 'http://localhost:3003',
    region: 'eu-west',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'eu-central-1',
    url: process.env.BACKEND_EU_CENTRAL || 'http://localhost:3004',
    region: 'eu-central',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'asia-northeast-1',
    url: process.env.BACKEND_ASIA_NORTHEAST || 'http://localhost:3005',
    region: 'asia-northeast',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'asia-southeast-1',
    url: process.env.BACKEND_ASIA_SOUTHEAST || 'http://localhost:3006',
    region: 'asia-southeast',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'asia-south-1',
    url: process.env.BACKEND_ASIA_SOUTH || 'http://localhost:3007',
    region: 'asia-south',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'aus-southeast-1',
    url: process.env.BACKEND_AUS_SOUTHEAST || 'http://localhost:3008',
    region: 'aus-southeast',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
  {
    id: 'sa-east-1',
    url: process.env.BACKEND_SA_EAST || 'http://localhost:3009',
    region: 'sa-east',
    healthy: true,
    currentLoad: 0,
    maxLoad: 1000,
    responseTime: 0,
    failureCount: 0,
    lastHealthCheck: new Date(),
    circuitBreakerOpen: false,
  },
];

/**
 * Initialize load balancer with backends
 */
export async function initializeLoadBalancer(): Promise<LoadBalancerService> {
  const logger = container.resolve(Logger);
  const loadBalancer = container.resolve(LoadBalancerService);

  try {
    logger.info('Initializing load balancer with backends...');

    // Filter backends based on environment
    const enabledBackends = DEFAULT_BACKENDS.filter((backend) => {
      // In development, only enable localhost backends
      if (process.env.NODE_ENV === 'development') {
        return backend.url.includes('localhost');
      }
      // In production, require environment variables
      return true;
    });

    if (enabledBackends.length === 0) {
      throw new Error('No backends configured');
    }

    await loadBalancer.initialize(enabledBackends);

    logger.info('Load balancer initialized successfully', {
      backendCount: enabledBackends.length,
      regions: [...new Set(enabledBackends.map((b) => b.region))],
    });

    return loadBalancer;
  } catch (error) {
    logger.error('Failed to initialize load balancer', {
      error: error instanceof Error ? error.message : 'Unknown error',
    });
    throw error;
  }
}

/**
 * Run as standalone script
 */
if (require.main === module) {
  initializeLoadBalancer()
    .then(() => {
      console.log('Load balancer initialized successfully');
      // Keep process running to maintain health checks
      process.on('SIGINT', async () => {
        console.log('Shutting down load balancer...');
        const loadBalancer = container.resolve(LoadBalancerService);
        await loadBalancer.shutdown();
        process.exit(0);
      });
    })
    .catch((error) => {
      console.error('Failed to initialize load balancer:', error);
      process.exit(1);
    });
}
