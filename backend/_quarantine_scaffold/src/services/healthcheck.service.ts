/**
 * Health Check Service for Multi-Region Monitoring
 * Phase 3 Week 1 Day 2
 */

import axios from 'axios';
import { CDNRegion, getCDNConfig } from '../config/cdn.config';
import { routingService } from './routing.service';

export interface HealthCheckResult {
  regionId: string;
  timestamp: Date;
  isHealthy: boolean;
  latency: number;
  httpStatus?: number;
  errorMessage?: string;
  checks: {
    http: boolean;
    latency: boolean;
    ssl: boolean;
    dns: boolean;
  };
}

export interface HealthCheckConfig {
  enabled: boolean;
  interval: number; // ms
  timeout: number; // ms
  retries: number;
  endpoints: string[];
}

export class HealthCheckService {
  private config = getCDNConfig();
  private checkIntervals: Map<string, NodeJS.Timeout> = new Map();
  private checkHistory: Map<string, HealthCheckResult[]> = new Map();
  private maxHistorySize = 100;
  private isRunning = false;

  /**
   * Start health checks for all regions
   */
  start(): void {
    if (this.isRunning) {
      console.log('Health checks already running');
      return;
    }

    if (!this.config.routing.healthCheck.enabled) {
      console.log('Health checks disabled in config');
      return;
    }

    console.log('Starting health checks for all regions...');
    this.isRunning = true;

    for (const region of this.config.regions) {
      if (!region.isActive) continue;

      this.startRegionHealthCheck(region);
    }
  }

  /**
   * Stop health checks for all regions
   */
  stop(): void {
    if (!this.isRunning) return;

    console.log('Stopping health checks...');
    this.isRunning = false;

    for (const [regionId, interval] of this.checkIntervals) {
      clearInterval(interval);
      this.checkIntervals.delete(regionId);
    }
  }

  /**
   * Start health check for specific region
   */
  private startRegionHealthCheck(region: CDNRegion): void {
    const checkInterval = this.config.routing.healthCheck.interval;

    // Perform initial check immediately
    this.performHealthCheck(region);

    // Schedule periodic checks
    const interval = setInterval(() => {
      this.performHealthCheck(region);
    }, checkInterval);

    this.checkIntervals.set(region.id, interval);
  }

  /**
   * Perform health check for region
   */
  private async performHealthCheck(region: CDNRegion): Promise<void> {
    const startTime = Date.now();
    const timeout = this.config.routing.healthCheck.timeout;

    try {
      // HTTP health check
      const httpResult = await this.checkHTTP(region, timeout);

      // DNS check
      const dnsResult = await this.checkDNS(region);

      // SSL check
      const sslResult = await this.checkSSL(region);

      const latency = Date.now() - startTime;
      const isHealthy =
        httpResult.success && dnsResult && sslResult && latency < timeout * 2;

      const result: HealthCheckResult = {
        regionId: region.id,
        timestamp: new Date(),
        isHealthy,
        latency,
        httpStatus: httpResult.status,
        errorMessage: httpResult.error,
        checks: {
          http: httpResult.success,
          latency: latency < timeout * 2,
          ssl: sslResult,
          dns: dnsResult,
        },
      };

      // Store result
      this.storeResult(region.id, result);

      // Update routing service
      const errorRate = this.calculateErrorRate(region.id);
      routingService.updateRegionHealth(region.id, isHealthy, latency, errorRate);

      // Log if unhealthy
      if (!isHealthy) {
        console.warn(
          `Region ${region.id} unhealthy: ${JSON.stringify(result.checks)}`
        );
      }
    } catch (error) {
      console.error(`Health check failed for ${region.id}:`, error);

      const result: HealthCheckResult = {
        regionId: region.id,
        timestamp: new Date(),
        isHealthy: false,
        latency: Date.now() - startTime,
        errorMessage: error instanceof Error ? error.message : 'Unknown error',
        checks: {
          http: false,
          latency: false,
          ssl: false,
          dns: false,
        },
      };

      this.storeResult(region.id, result);
      routingService.updateRegionHealth(region.id, false);
    }
  }

  /**
   * Check HTTP endpoint
   */
  private async checkHTTP(
    region: CDNRegion,
    timeout: number
  ): Promise<{ success: boolean; status?: number; error?: string }> {
    try {
      const response = await axios.get(`https://${region.endpoint}/health`, {
        timeout,
        validateStatus: () => true, // Don't throw on any status
        headers: {
          'User-Agent': 'FinanceAI-HealthCheck/1.0',
        },
      });

      return {
        success: response.status >= 200 && response.status < 300,
        status: response.status,
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'HTTP check failed',
      };
    }
  }

  /**
   * Check DNS resolution
   */
  private async checkDNS(region: CDNRegion): Promise<boolean> {
    try {
      const dns = require('dns').promises;
      const addresses = await dns.resolve4(region.endpoint);
      return addresses && addresses.length > 0;
    } catch (error) {
      return false;
    }
  }

  /**
   * Check SSL certificate
   */
  private async checkSSL(region: CDNRegion): Promise<boolean> {
    try {
      const response = await axios.get(`https://${region.endpoint}/`, {
        timeout: 5000,
        validateStatus: () => true,
      });

      // If we got a response over HTTPS, SSL is valid
      return true;
    } catch (error: any) {
      // Check if error is SSL-related
      if (
        error.code === 'CERT_HAS_EXPIRED' ||
        error.code === 'DEPTH_ZERO_SELF_SIGNED_CERT' ||
        error.code === 'UNABLE_TO_VERIFY_LEAF_SIGNATURE'
      ) {
        return false;
      }
      // Other errors might not be SSL-related
      return true;
    }
  }

  /**
   * Store health check result
   */
  private storeResult(regionId: string, result: HealthCheckResult): void {
    let history = this.checkHistory.get(regionId) || [];
    history.push(result);

    // Keep only last N results
    if (history.length > this.maxHistorySize) {
      history = history.slice(-this.maxHistorySize);
    }

    this.checkHistory.set(regionId, history);
  }

  /**
   * Calculate error rate for region
   */
  private calculateErrorRate(regionId: string): number {
    const history = this.checkHistory.get(regionId) || [];
    if (history.length === 0) return 0;

    // Use last 20 checks
    const recentHistory = history.slice(-20);
    const failures = recentHistory.filter((r) => !r.isHealthy).length;

    return failures / recentHistory.length;
  }

  /**
   * Get latest health check result
   */
  getLatestResult(regionId: string): HealthCheckResult | undefined {
    const history = this.checkHistory.get(regionId);
    return history ? history[history.length - 1] : undefined;
  }

  /**
   * Get health check history
   */
  getHistory(regionId: string, limit?: number): HealthCheckResult[] {
    const history = this.checkHistory.get(regionId) || [];
    return limit ? history.slice(-limit) : history;
  }

  /**
   * Get all regions health status
   */
  getAllRegionsStatus(): Map<string, HealthCheckResult | undefined> {
    const status = new Map<string, HealthCheckResult | undefined>();

    for (const region of this.config.regions) {
      status.set(region.id, this.getLatestResult(region.id));
    }

    return status;
  }

  /**
   * Get health summary
   */
  getHealthSummary(): {
    totalRegions: number;
    healthyRegions: number;
    unhealthyRegions: number;
    averageLatency: number;
    uptime: number;
  } {
    const regions = this.config.regions.filter((r) => r.isActive);
    let healthyCount = 0;
    let totalLatency = 0;
    let latencyCount = 0;
    let totalChecks = 0;
    let successfulChecks = 0;

    for (const region of regions) {
      const latest = this.getLatestResult(region.id);
      if (latest) {
        if (latest.isHealthy) {
          healthyCount++;
        }
        totalLatency += latest.latency;
        latencyCount++;
      }

      const history = this.checkHistory.get(region.id) || [];
      totalChecks += history.length;
      successfulChecks += history.filter((r) => r.isHealthy).length;
    }

    return {
      totalRegions: regions.length,
      healthyRegions: healthyCount,
      unhealthyRegions: regions.length - healthyCount,
      averageLatency: latencyCount > 0 ? totalLatency / latencyCount : 0,
      uptime: totalChecks > 0 ? successfulChecks / totalChecks : 1,
    };
  }

  /**
   * Force health check for region
   */
  async forceCheck(regionId: string): Promise<HealthCheckResult | null> {
    const region = this.config.regions.find((r) => r.id === regionId);
    if (!region) {
      return null;
    }

    await this.performHealthCheck(region);
    return this.getLatestResult(regionId) || null;
  }

  /**
   * Clear history for region
   */
  clearHistory(regionId: string): void {
    this.checkHistory.delete(regionId);
  }

  /**
   * Clear all history
   */
  clearAllHistory(): void {
    this.checkHistory.clear();
  }

  /**
   * Get service status
   */
  getStatus(): {
    isRunning: boolean;
    activeChecks: number;
    totalHistory: number;
  } {
    let totalHistory = 0;
    for (const history of this.checkHistory.values()) {
      totalHistory += history.length;
    }

    return {
      isRunning: this.isRunning,
      activeChecks: this.checkIntervals.size,
      totalHistory,
    };
  }
}

export const healthCheckService = new HealthCheckService();
