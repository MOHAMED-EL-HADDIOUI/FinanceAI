/**
 * Routing Service for Multi-Region Traffic Distribution
 * Phase 3 Week 1 Day 2
 */

import { CDNRegion, getCDNConfig } from '../config/cdn.config';
import { geoipService } from '../utils/geoip';

export interface RoutingDecision {
  region: CDNRegion;
  reason: 'latency' | 'geo' | 'weighted' | 'failover' | 'health';
  latency?: number;
  confidence: number; // 0-1
  alternatives: Array<{ region: CDNRegion; score: number }>;
}

export interface RegionHealth {
  regionId: string;
  isHealthy: boolean;
  latency: number;
  errorRate: number;
  lastCheck: Date;
  consecutiveFailures: number;
}

export interface RoutingMetrics {
  totalRequests: number;
  routingDecisions: Map<string, number>; // regionId -> count
  averageLatency: Map<string, number>; // regionId -> latency
  failovers: number;
}

export class RoutingService {
  private config = getCDNConfig();
  private regionHealth: Map<string, RegionHealth> = new Map();
  private latencyCache: Map<string, Map<string, number>> = new Map(); // clientIP -> regionId -> latency
  private metrics: RoutingMetrics = {
    totalRequests: 0,
    routingDecisions: new Map(),
    averageLatency: new Map(),
    failovers: 0,
  };

  constructor() {
    this.initializeRegionHealth();
  }

  /**
   * Initialize region health states
   */
  private initializeRegionHealth(): void {
    for (const region of this.config.regions) {
      this.regionHealth.set(region.id, {
        regionId: region.id,
        isHealthy: true,
        latency: 0,
        errorRate: 0,
        lastCheck: new Date(),
        consecutiveFailures: 0,
      });
    }
  }

  /**
   * Route request to optimal region
   */
  async routeRequest(
    clientIp: string,
    options?: {
      strategy?: 'latency' | 'geo' | 'weighted' | 'failover';
      preferredRegion?: string;
      excludeRegions?: string[];
    }
  ): Promise<RoutingDecision> {
    this.metrics.totalRequests++;

    const strategy = options?.strategy || this.config.routing.strategy;
    const excludeRegions = options?.excludeRegions || [];

    // Filter available regions
    const availableRegions = this.config.regions.filter(
      (region) =>
        region.isActive &&
        !excludeRegions.includes(region.id) &&
        this.isRegionHealthy(region.id)
    );

    if (availableRegions.length === 0) {
      // All regions unhealthy - use failover
      return this.failoverRouting(clientIp);
    }

    // Check preferred region first
    if (options?.preferredRegion) {
      const preferred = availableRegions.find(
        (r) => r.id === options.preferredRegion
      );
      if (preferred) {
        return this.createDecision(preferred, 'weighted', 1.0);
      }
    }

    // Route based on strategy
    switch (strategy) {
      case 'latency':
        return await this.latencyBasedRouting(clientIp, availableRegions);
      case 'geo':
        return await this.geoBasedRouting(clientIp, availableRegions);
      case 'weighted':
        return this.weightedRouting(availableRegions);
      case 'failover':
        return this.failoverRouting(clientIp);
      default:
        return await this.latencyBasedRouting(clientIp, availableRegions);
    }
  }

  /**
   * Latency-based routing (default)
   */
  private async latencyBasedRouting(
    clientIp: string,
    regions: CDNRegion[]
  ): Promise<RoutingDecision> {
    // Get client location
    const geoData = await geoipService.lookup(clientIp);
    if (!geoData) {
      // Fallback to geo-based routing
      return this.geoBasedRouting(clientIp, regions);
    }

    // Calculate distances and estimated latencies
    const scores = regions.map((region) => {
      const distance = this.calculateDistance(
        geoData.latitude,
        geoData.longitude,
        region.latitude,
        region.longitude
      );

      // Estimated latency: base (30ms) + distance factor (0.1ms/km)
      const estimatedLatency = 30 + distance * 0.1;

      // Get actual latency from health checks if available
      const health = this.regionHealth.get(region.id);
      const actualLatency = health?.latency || estimatedLatency;

      // Blend estimated and actual latency (70% actual, 30% estimated)
      const latency = actualLatency * 0.7 + estimatedLatency * 0.3;

      // Score: lower latency = higher score
      const score = 1000 / (latency + 1);

      return { region, latency, score, distance };
    });

    // Sort by score (highest first)
    scores.sort((a, b) => b.score - a.score);

    const best = scores[0];
    const alternatives = scores.slice(1, 4).map((s) => ({
      region: s.region,
      score: s.score,
    }));

    this.updateMetrics(best.region.id, best.latency);

    return {
      region: best.region,
      reason: 'latency',
      latency: best.latency,
      confidence: this.calculateConfidence(scores),
      alternatives,
    };
  }

  /**
   * Geo-based routing (nearest region)
   */
  private async geoBasedRouting(
    clientIp: string,
    regions: CDNRegion[]
  ): Promise<RoutingDecision> {
    // Get client location
    const geoData = await geoipService.lookup(clientIp);

    if (geoData) {
      // Find region by country first
      const countryMatch = regions.find((r) =>
        r.countries.includes(geoData.countryCode)
      );
      if (countryMatch) {
        return this.createDecision(countryMatch, 'geo', 0.95);
      }

      // Find nearest region by coordinates
      const scores = regions.map((region) => {
        const distance = this.calculateDistance(
          geoData.latitude,
          geoData.longitude,
          region.latitude,
          region.longitude
        );
        return { region, distance, score: 1000 / (distance + 1) };
      });

      scores.sort((a, b) => a.distance - b.distance);
      const nearest = scores[0];

      const alternatives = scores.slice(1, 4).map((s) => ({
        region: s.region,
        score: s.score,
      }));

      this.updateMetrics(nearest.region.id);

      return {
        region: nearest.region,
        reason: 'geo',
        confidence: 0.85,
        alternatives,
      };
    }

    // Fallback to weighted routing
    return this.weightedRouting(regions);
  }

  /**
   * Weighted routing (load distribution)
   */
  private weightedRouting(regions: CDNRegion[]): RoutingDecision {
    // Calculate weights based on current load
    const weights = regions.map((region) => {
      const health = this.regionHealth.get(region.id);
      const requestCount = this.metrics.routingDecisions.get(region.id) || 0;
      const totalRequests = this.metrics.totalRequests || 1;

      // Lower current load = higher weight
      const loadFactor = 1 - requestCount / totalRequests;

      // Better health = higher weight
      const healthFactor = health?.isHealthy
        ? 1 - (health.errorRate || 0)
        : 0.1;

      const weight = loadFactor * 0.6 + healthFactor * 0.4;

      return { region, weight };
    });

    // Weighted random selection
    const totalWeight = weights.reduce((sum, w) => sum + w.weight, 0);
    let random = Math.random() * totalWeight;

    for (const item of weights) {
      random -= item.weight;
      if (random <= 0) {
        this.updateMetrics(item.region.id);
        return this.createDecision(item.region, 'weighted', 0.75);
      }
    }

    // Fallback to first region
    const selected = weights[0];
    this.updateMetrics(selected.region.id);
    return this.createDecision(selected.region, 'weighted', 0.75);
  }

  /**
   * Failover routing (when primary regions fail)
   */
  private failoverRouting(clientIp: string): RoutingDecision {
    this.metrics.failovers++;

    // Find fallback region
    const fallbackRegionId = this.config.routing.fallback.region;
    const fallbackRegion = this.config.regions.find(
      (r) => r.id === fallbackRegionId
    );

    if (!fallbackRegion) {
      // Last resort: return first active region
      const firstActive = this.config.regions.find((r) => r.isActive);
      if (firstActive) {
        return this.createDecision(firstActive, 'failover', 0.5);
      }

      throw new Error('No regions available for routing');
    }

    return this.createDecision(fallbackRegion, 'failover', 0.6);
  }

  /**
   * Update region health status
   */
  updateRegionHealth(
    regionId: string,
    isHealthy: boolean,
    latency?: number,
    errorRate?: number
  ): void {
    const current = this.regionHealth.get(regionId);
    if (!current) return;

    current.isHealthy = isHealthy;
    current.lastCheck = new Date();

    if (latency !== undefined) {
      current.latency = latency;
    }

    if (errorRate !== undefined) {
      current.errorRate = errorRate;
    }

    if (!isHealthy) {
      current.consecutiveFailures++;
    } else {
      current.consecutiveFailures = 0;
    }

    this.regionHealth.set(regionId, current);
  }

  /**
   * Check if region is healthy
   */
  isRegionHealthy(regionId: string): boolean {
    const health = this.regionHealth.get(regionId);
    if (!health) return false;

    // Region is unhealthy if:
    // 1. Marked as unhealthy
    // 2. Too many consecutive failures
    // 3. Error rate too high
    const maxFailures = this.config.routing.healthCheck.unhealthyThreshold;

    return (
      health.isHealthy &&
      health.consecutiveFailures < maxFailures &&
      health.errorRate < 0.5
    );
  }

  /**
   * Get region health status
   */
  getRegionHealth(regionId: string): RegionHealth | undefined {
    return this.regionHealth.get(regionId);
  }

  /**
   * Get all region health statuses
   */
  getAllRegionHealth(): Map<string, RegionHealth> {
    return new Map(this.regionHealth);
  }

  /**
   * Get routing metrics
   */
  getMetrics(): RoutingMetrics {
    return {
      ...this.metrics,
      routingDecisions: new Map(this.metrics.routingDecisions),
      averageLatency: new Map(this.metrics.averageLatency),
    };
  }

  /**
   * Reset metrics
   */
  resetMetrics(): void {
    this.metrics = {
      totalRequests: 0,
      routingDecisions: new Map(),
      averageLatency: new Map(),
      failovers: 0,
    };
  }

  /**
   * Calculate distance between two coordinates (Haversine)
   */
  private calculateDistance(
    lat1: number,
    lon1: number,
    lat2: number,
    lon2: number
  ): number {
    const R = 6371; // Earth's radius in km
    const dLat = this.toRadians(lat2 - lat1);
    const dLon = this.toRadians(lon2 - lon1);

    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(this.toRadians(lat1)) *
        Math.cos(this.toRadians(lat2)) *
        Math.sin(dLon / 2) *
        Math.sin(dLon / 2);

    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  }

  private toRadians(degrees: number): number {
    return degrees * (Math.PI / 180);
  }

  /**
   * Create routing decision object
   */
  private createDecision(
    region: CDNRegion,
    reason: RoutingDecision['reason'],
    confidence: number
  ): RoutingDecision {
    return {
      region,
      reason,
      confidence,
      alternatives: [],
    };
  }

  /**
   * Calculate confidence based on score distribution
   */
  private calculateConfidence(
    scores: Array<{ score: number }>
  ): number {
    if (scores.length < 2) return 1.0;

    const best = scores[0].score;
    const second = scores[1].score;

    // Higher confidence if best is significantly better than second
    const gap = (best - second) / best;
    return Math.min(0.5 + gap, 1.0);
  }

  /**
   * Update routing metrics
   */
  private updateMetrics(regionId: string, latency?: number): void {
    // Update decision count
    const currentCount = this.metrics.routingDecisions.get(regionId) || 0;
    this.metrics.routingDecisions.set(regionId, currentCount + 1);

    // Update average latency
    if (latency !== undefined) {
      const currentLatency = this.metrics.averageLatency.get(regionId) || 0;
      const count = currentCount + 1;
      const newAverage = (currentLatency * currentCount + latency) / count;
      this.metrics.averageLatency.set(regionId, newAverage);
    }
  }
}

export const routingService = new RoutingService();
