/**
 * Latency Monitoring Service for Performance Tracking
 * Phase 3 Week 1 Day 4
 */

import { routingService } from './routing.service';
import { healthCheckService } from './healthcheck.service';
import { getCDNConfig } from '../config/cdn.config';

export interface LatencyMeasurement {
  id: string;
  timestamp: Date;
  sourceRegion: string;
  destinationRegion: string;
  latency: number; // ms
  type: 'http' | 'dns' | 'tcp' | 'roundtrip';
  status: 'success' | 'timeout' | 'error';
  errorMessage?: string;
}

export interface LatencyAlert {
  id: string;
  timestamp: Date;
  region: string;
  severity: 'info' | 'warning' | 'critical';
  message: string;
  currentLatency: number;
  threshold: number;
  measurements: LatencyMeasurement[];
}

export interface LatencyThresholds {
  warning: number; // ms
  critical: number; // ms
  consecutiveFailures: number;
}

export interface LatencyStats {
  region: string;
  min: number;
  max: number;
  avg: number;
  p50: number;
  p95: number;
  p99: number;
  measurements: number;
}

export class LatencyService {
  private config = getCDNConfig();
  private measurements: Map<string, LatencyMeasurement[]> = new Map();
  private alerts: LatencyAlert[] = [];
  private maxMeasurementsPerRegion = 1000;
  private maxAlerts = 100;

  private thresholds: LatencyThresholds = {
    warning: 200, // 200ms
    critical: 500, // 500ms
    consecutiveFailures: 3,
  };

  /**
   * Measure latency between regions
   */
  async measureLatency(
    sourceRegion: string,
    destinationRegion: string,
    type: LatencyMeasurement['type'] = 'roundtrip'
  ): Promise<LatencyMeasurement> {
    const startTime = Date.now();
    let latency = 0;
    let status: LatencyMeasurement['status'] = 'success';
    let errorMessage: string | undefined;

    try {
      switch (type) {
        case 'http':
          latency = await this.measureHTTPLatency(destinationRegion);
          break;
        case 'dns':
          latency = await this.measureDNSLatency(destinationRegion);
          break;
        case 'tcp':
          latency = await this.measureTCPLatency(destinationRegion);
          break;
        case 'roundtrip':
          latency = await this.measureRoundTripLatency(
            sourceRegion,
            destinationRegion
          );
          break;
      }
    } catch (error) {
      status = 'error';
      errorMessage = error instanceof Error ? error.message : 'Unknown error';
      latency = Date.now() - startTime;
    }

    const measurement: LatencyMeasurement = {
      id: `${sourceRegion}-${destinationRegion}-${Date.now()}`,
      timestamp: new Date(),
      sourceRegion,
      destinationRegion,
      latency,
      type,
      status,
      errorMessage,
    };

    // Store measurement
    this.storeMeasurement(destinationRegion, measurement);

    // Check thresholds
    this.checkThresholds(destinationRegion, latency);

    return measurement;
  }

  /**
   * Measure HTTP latency
   */
  private async measureHTTPLatency(region: string): Promise<number> {
    const axios = require('axios');
    const regionConfig = this.config.regions.find((r) => r.id === region);
    if (!regionConfig) throw new Error('Region not found');

    const startTime = Date.now();
    await axios.get(`https://${regionConfig.endpoint}/health`, {
      timeout: 5000,
    });
    return Date.now() - startTime;
  }

  /**
   * Measure DNS latency
   */
  private async measureDNSLatency(region: string): Promise<number> {
    const dns = require('dns').promises;
    const regionConfig = this.config.regions.find((r) => r.id === region);
    if (!regionConfig) throw new Error('Region not found');

    const startTime = Date.now();
    await dns.resolve4(regionConfig.endpoint);
    return Date.now() - startTime;
  }

  /**
   * Measure TCP latency
   */
  private async measureTCPLatency(region: string): Promise<number> {
    const net = require('net');
    const regionConfig = this.config.regions.find((r) => r.id === region);
    if (!regionConfig) throw new Error('Region not found');

    return new Promise((resolve, reject) => {
      const startTime = Date.now();
      const socket = net.createConnection({ host: regionConfig.endpoint, port: 443 });

      socket.on('connect', () => {
        const latency = Date.now() - startTime;
        socket.destroy();
        resolve(latency);
      });

      socket.on('error', (error: Error) => {
        socket.destroy();
        reject(error);
      });

      socket.setTimeout(5000, () => {
        socket.destroy();
        reject(new Error('TCP connection timeout'));
      });
    });
  }

  /**
   * Measure round-trip latency
   */
  private async measureRoundTripLatency(
    sourceRegion: string,
    destinationRegion: string
  ): Promise<number> {
    // Simplified: use HTTP latency as approximation
    // In production, would use actual round-trip measurement
    const httpLatency = await this.measureHTTPLatency(destinationRegion);
    return httpLatency * 2; // Round-trip approximation
  }

  /**
   * Store measurement
   */
  private storeMeasurement(
    region: string,
    measurement: LatencyMeasurement
  ): void {
    let measurements = this.measurements.get(region) || [];
    measurements.push(measurement);

    // Keep only last N measurements
    if (measurements.length > this.maxMeasurementsPerRegion) {
      measurements = measurements.slice(-this.maxMeasurementsPerRegion);
    }

    this.measurements.set(region, measurements);
  }

  /**
   * Check thresholds and create alerts
   */
  private checkThresholds(region: string, latency: number): void {
    if (latency >= this.thresholds.critical) {
      this.createAlert(region, 'critical', latency, this.thresholds.critical);
    } else if (latency >= this.thresholds.warning) {
      this.createAlert(region, 'warning', latency, this.thresholds.warning);
    }
  }

  /**
   * Create latency alert
   */
  private createAlert(
    region: string,
    severity: LatencyAlert['severity'],
    currentLatency: number,
    threshold: number
  ): void {
    const measurements = this.measurements.get(region) || [];
    const recentMeasurements = measurements.slice(-5);

    const alert: LatencyAlert = {
      id: `alert-${region}-${Date.now()}`,
      timestamp: new Date(),
      region,
      severity,
      message: `Latency in ${region} exceeded ${threshold}ms threshold: ${currentLatency}ms`,
      currentLatency,
      threshold,
      measurements: recentMeasurements,
    };

    this.alerts.push(alert);

    // Keep only last N alerts
    if (this.alerts.length > this.maxAlerts) {
      this.alerts = this.alerts.slice(-this.maxAlerts);
    }

    // Log critical alerts
    if (severity === 'critical') {
      console.error('CRITICAL LATENCY ALERT:', alert);
    } else if (severity === 'warning') {
      console.warn('LATENCY WARNING:', alert);
    }
  }

  /**
   * Get latency statistics for region
   */
  getStats(region: string): LatencyStats | null {
    const measurements = this.measurements.get(region);
    if (!measurements || measurements.length === 0) {
      return null;
    }

    const latencies = measurements
      .filter((m) => m.status === 'success')
      .map((m) => m.latency)
      .sort((a, b) => a - b);

    if (latencies.length === 0) {
      return null;
    }

    const sum = latencies.reduce((a, b) => a + b, 0);

    return {
      region,
      min: latencies[0],
      max: latencies[latencies.length - 1],
      avg: sum / latencies.length,
      p50: this.percentile(latencies, 0.5),
      p95: this.percentile(latencies, 0.95),
      p99: this.percentile(latencies, 0.99),
      measurements: latencies.length,
    };
  }

  /**
   * Calculate percentile
   */
  private percentile(sorted: number[], p: number): number {
    const index = Math.ceil(sorted.length * p) - 1;
    return sorted[Math.max(0, index)];
  }

  /**
   * Get all region statistics
   */
  getAllStats(): Map<string, LatencyStats> {
    const stats = new Map<string, LatencyStats>();

    for (const region of this.config.regions) {
      const regionStats = this.getStats(region.id);
      if (regionStats) {
        stats.set(region.id, regionStats);
      }
    }

    return stats;
  }

  /**
   * Get recent measurements
   */
  getMeasurements(region: string, limit?: number): LatencyMeasurement[] {
    const measurements = this.measurements.get(region) || [];
    return limit ? measurements.slice(-limit) : measurements;
  }

  /**
   * Get alerts
   */
  getAlerts(severity?: LatencyAlert['severity'], limit?: number): LatencyAlert[] {
    let filteredAlerts = this.alerts;

    if (severity) {
      filteredAlerts = filteredAlerts.filter((a) => a.severity === severity);
    }

    return limit ? filteredAlerts.slice(-limit) : filteredAlerts;
  }

  /**
   * Clear old measurements
   */
  clearOldMeasurements(olderThan: Date): number {
    let totalCleared = 0;

    for (const [region, measurements] of this.measurements) {
      const before = measurements.length;
      const filtered = measurements.filter((m) => m.timestamp >= olderThan);
      this.measurements.set(region, filtered);
      totalCleared += before - filtered.length;
    }

    return totalCleared;
  }

  /**
   * Clear old alerts
   */
  clearOldAlerts(olderThan: Date): number {
    const before = this.alerts.length;
    this.alerts = this.alerts.filter((a) => a.timestamp >= olderThan);
    return before - this.alerts.length;
  }

  /**
   * Update thresholds
   */
  updateThresholds(thresholds: Partial<LatencyThresholds>): void {
    this.thresholds = { ...this.thresholds, ...thresholds };
  }

  /**
   * Get thresholds
   */
  getThresholds(): LatencyThresholds {
    return { ...this.thresholds };
  }

  /**
   * Start continuous monitoring
   */
  startMonitoring(intervalSeconds: number = 60): NodeJS.Timeout {
    return setInterval(async () => {
      for (const region of this.config.regions) {
        if (!region.isActive) continue;

        try {
          await this.measureLatency('local', region.id, 'roundtrip');
        } catch (error) {
          console.error(`Failed to measure latency for ${region.id}:`, error);
        }
      }
    }, intervalSeconds * 1000);
  }

  /**
   * Stop monitoring
   */
  stopMonitoring(interval: NodeJS.Timeout): void {
    clearInterval(interval);
  }

  /**
   * Get summary
   */
  getSummary(): {
    totalMeasurements: number;
    totalAlerts: number;
    criticalAlerts: number;
    warningAlerts: number;
    avgLatency: number;
    regionsMonitored: number;
  } {
    let totalMeasurements = 0;
    let totalLatency = 0;

    for (const measurements of this.measurements.values()) {
      const successfulMeasurements = measurements.filter(
        (m) => m.status === 'success'
      );
      totalMeasurements += successfulMeasurements.length;
      totalLatency += successfulMeasurements.reduce((sum, m) => sum + m.latency, 0);
    }

    return {
      totalMeasurements,
      totalAlerts: this.alerts.length,
      criticalAlerts: this.alerts.filter((a) => a.severity === 'critical').length,
      warningAlerts: this.alerts.filter((a) => a.severity === 'warning').length,
      avgLatency: totalMeasurements > 0 ? totalLatency / totalMeasurements : 0,
      regionsMonitored: this.measurements.size,
    };
  }
}

export const latencyService = new LatencyService();
