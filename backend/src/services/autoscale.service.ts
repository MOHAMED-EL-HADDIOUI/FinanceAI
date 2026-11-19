/**
 * Auto-Scaling Service for Dynamic Resource Management
 * Phase 3 Week 1 Day 5
 */

import { metricsService } from './metrics.service';

export interface ScalingRule {
  id: string;
  name: string;
  enabled: boolean;
  metric: string;
  threshold: number;
  operator: '>' | '<' | '>=' | '<=' | '==' | '!=';
  action: 'scale_up' | 'scale_down' | 'alert';
  cooldownSeconds: number;
  minInstances: number;
  maxInstances: number;
  scaleStep: number;
  lastTriggered?: Date;
}

export interface ScalingEvent {
  id: string;
  timestamp: Date;
  ruleId: string;
  ruleName: string;
  metric: string;
  currentValue: number;
  threshold: number;
  action: ScalingRule['action'];
  previousInstances: number;
  newInstances: number;
  success: boolean;
  error?: string;
}

export interface CapacityPlan {
  currentInstances: number;
  recommendedInstances: number;
  utilizationPercent: number;
  projectedGrowth: number; // % per month
  headroom: number; // % buffer
  estimatedCost: number; // $ per month
}

export class AutoScaleService {
  private rules: Map<string, ScalingRule> = new Map();
  private events: ScalingEvent[] = [];
  private maxEvents = 1000;
  private currentInstances = 1;
  private isMonitoring = false;
  private monitorInterval?: NodeJS.Timeout;

  constructor() {
    this.initializeDefaultRules();
  }

  /**
   * Initialize default scaling rules
   */
  private initializeDefaultRules(): void {
    // CPU-based scaling
    this.addRule({
      id: 'cpu-scale-up',
      name: 'CPU High - Scale Up',
      enabled: true,
      metric: 'cpu_usage_percent',
      threshold: 80,
      operator: '>=',
      action: 'scale_up',
      cooldownSeconds: 300, // 5 minutes
      minInstances: 1,
      maxInstances: 10,
      scaleStep: 1,
    });

    this.addRule({
      id: 'cpu-scale-down',
      name: 'CPU Low - Scale Down',
      enabled: true,
      metric: 'cpu_usage_percent',
      threshold: 30,
      operator: '<=',
      action: 'scale_down',
      cooldownSeconds: 600, // 10 minutes
      minInstances: 1,
      maxInstances: 10,
      scaleStep: 1,
    });

    // Memory-based scaling
    this.addRule({
      id: 'memory-scale-up',
      name: 'Memory High - Scale Up',
      enabled: true,
      metric: 'memory_usage_percent',
      threshold: 85,
      operator: '>=',
      action: 'scale_up',
      cooldownSeconds: 300,
      minInstances: 1,
      maxInstances: 10,
      scaleStep: 1,
    });

    // Request rate scaling
    this.addRule({
      id: 'requests-scale-up',
      name: 'High Request Rate - Scale Up',
      enabled: true,
      metric: 'http_requests_per_second',
      threshold: 1000,
      operator: '>=',
      action: 'scale_up',
      cooldownSeconds: 180, // 3 minutes
      minInstances: 1,
      maxInstances: 20,
      scaleStep: 2, // Scale by 2 for traffic spikes
    });

    // Response time scaling
    this.addRule({
      id: 'latency-alert',
      name: 'High Latency - Alert',
      enabled: true,
      metric: 'http_request_duration_ms_avg',
      threshold: 500,
      operator: '>=',
      action: 'alert',
      cooldownSeconds: 60,
      minInstances: 1,
      maxInstances: 10,
      scaleStep: 0,
    });
  }

  /**
   * Add scaling rule
   */
  addRule(rule: ScalingRule): void {
    this.rules.set(rule.id, rule);
  }

  /**
   * Update scaling rule
   */
  updateRule(ruleId: string, updates: Partial<ScalingRule>): boolean {
    const rule = this.rules.get(ruleId);
    if (!rule) return false;

    Object.assign(rule, updates);
    return true;
  }

  /**
   * Delete scaling rule
   */
  deleteRule(ruleId: string): boolean {
    return this.rules.delete(ruleId);
  }

  /**
   * Enable/disable rule
   */
  toggleRule(ruleId: string, enabled: boolean): boolean {
    const rule = this.rules.get(ruleId);
    if (!rule) return false;

    rule.enabled = enabled;
    return true;
  }

  /**
   * Get all rules
   */
  getRules(): ScalingRule[] {
    return Array.from(this.rules.values());
  }

  /**
   * Get rule by ID
   */
  getRule(ruleId: string): ScalingRule | undefined {
    return this.rules.get(ruleId);
  }

  /**
   * Evaluate scaling rules
   */
  async evaluateRules(): Promise<ScalingEvent[]> {
    const events: ScalingEvent[] = [];

    for (const rule of this.rules.values()) {
      if (!rule.enabled) continue;

      // Check cooldown
      if (rule.lastTriggered) {
        const timeSinceTriggered =
          (Date.now() - rule.lastTriggered.getTime()) / 1000;
        if (timeSinceTriggered < rule.cooldownSeconds) {
          continue;
        }
      }

      // Get current metric value
      const currentValue = await this.getMetricValue(rule.metric);
      if (currentValue === null) continue;

      // Check if rule condition is met
      if (this.evaluateCondition(currentValue, rule.operator, rule.threshold)) {
        const event = await this.triggerRule(rule, currentValue);
        events.push(event);
        this.storeEvent(event);
      }
    }

    return events;
  }

  /**
   * Get metric value
   */
  private async getMetricValue(metric: string): Promise<number | null> {
    // In production, would query actual metrics
    // For now, return simulated values
    switch (metric) {
      case 'cpu_usage_percent':
        return Math.random() * 100;
      case 'memory_usage_percent':
        return Math.random() * 100;
      case 'http_requests_per_second':
        return Math.random() * 2000;
      case 'http_request_duration_ms_avg':
        return Math.random() * 1000;
      default:
        return null;
    }
  }

  /**
   * Evaluate condition
   */
  private evaluateCondition(
    value: number,
    operator: ScalingRule['operator'],
    threshold: number
  ): boolean {
    switch (operator) {
      case '>':
        return value > threshold;
      case '<':
        return value < threshold;
      case '>=':
        return value >= threshold;
      case '<=':
        return value <= threshold;
      case '==':
        return value === threshold;
      case '!=':
        return value !== threshold;
      default:
        return false;
    }
  }

  /**
   * Trigger scaling rule
   */
  private async triggerRule(
    rule: ScalingRule,
    currentValue: number
  ): Promise<ScalingEvent> {
    const previousInstances = this.currentInstances;
    let newInstances = previousInstances;
    let success = true;
    let error: string | undefined;

    try {
      if (rule.action === 'scale_up') {
        newInstances = Math.min(
          previousInstances + rule.scaleStep,
          rule.maxInstances
        );
        await this.scaleUp(newInstances - previousInstances);
      } else if (rule.action === 'scale_down') {
        newInstances = Math.max(
          previousInstances - rule.scaleStep,
          rule.minInstances
        );
        await this.scaleDown(previousInstances - newInstances);
      } else if (rule.action === 'alert') {
        console.warn(`SCALING ALERT: ${rule.name} - ${rule.metric} = ${currentValue}`);
      }

      rule.lastTriggered = new Date();
    } catch (err) {
      success = false;
      error = err instanceof Error ? err.message : 'Unknown error';
    }

    return {
      id: `event-${Date.now()}`,
      timestamp: new Date(),
      ruleId: rule.id,
      ruleName: rule.name,
      metric: rule.metric,
      currentValue,
      threshold: rule.threshold,
      action: rule.action,
      previousInstances,
      newInstances,
      success,
      error,
    };
  }

  /**
   * Scale up instances
   */
  private async scaleUp(count: number): Promise<void> {
    console.log(`Scaling UP by ${count} instances`);
    this.currentInstances += count;

    // In production, would call cloud provider API
    // e.g., AWS Auto Scaling, GCP Managed Instance Groups, K8s HPA
  }

  /**
   * Scale down instances
   */
  private async scaleDown(count: number): Promise<void> {
    console.log(`Scaling DOWN by ${count} instances`);
    this.currentInstances -= count;

    // In production, would call cloud provider API
  }

  /**
   * Store scaling event
   */
  private storeEvent(event: ScalingEvent): void {
    this.events.push(event);

    // Keep only last N events
    if (this.events.length > this.maxEvents) {
      this.events = this.events.slice(-this.maxEvents);
    }
  }

  /**
   * Get scaling events
   */
  getEvents(limit?: number): ScalingEvent[] {
    return limit ? this.events.slice(-limit) : this.events;
  }

  /**
   * Get events by rule
   */
  getEventsByRule(ruleId: string, limit?: number): ScalingEvent[] {
    const filtered = this.events.filter((e) => e.ruleId === ruleId);
    return limit ? filtered.slice(-limit) : filtered;
  }

  /**
   * Get capacity plan
   */
  async getCapacityPlan(): Promise<CapacityPlan> {
    // Get current metrics
    const cpuUsage = (await this.getMetricValue('cpu_usage_percent')) || 50;
    const memoryUsage = (await this.getMetricValue('memory_usage_percent')) || 50;

    // Calculate utilization (max of CPU and memory)
    const utilizationPercent = Math.max(cpuUsage, memoryUsage);

    // Target 70% utilization with 20% headroom
    const targetUtilization = 70;
    const headroom = 20;

    // Calculate recommended instances
    const recommendedInstances = Math.ceil(
      (this.currentInstances * utilizationPercent) / targetUtilization
    );

    // Estimate growth (simplified)
    const projectedGrowth = 10; // 10% per month

    // Estimate cost (simplified: $100 per instance per month)
    const costPerInstance = 100;
    const estimatedCost = recommendedInstances * costPerInstance;

    return {
      currentInstances: this.currentInstances,
      recommendedInstances: Math.max(1, recommendedInstances),
      utilizationPercent,
      projectedGrowth,
      headroom,
      estimatedCost,
    };
  }

  /**
   * Start auto-scaling monitoring
   */
  startMonitoring(intervalSeconds: number = 60): void {
    if (this.isMonitoring) {
      console.log('Auto-scaling monitoring already running');
      return;
    }

    console.log('Starting auto-scaling monitoring...');
    this.isMonitoring = true;

    this.monitorInterval = setInterval(async () => {
      try {
        await this.evaluateRules();
      } catch (error) {
        console.error('Auto-scaling evaluation error:', error);
      }
    }, intervalSeconds * 1000);
  }

  /**
   * Stop auto-scaling monitoring
   */
  stopMonitoring(): void {
    if (!this.isMonitoring) return;

    console.log('Stopping auto-scaling monitoring');
    this.isMonitoring = false;

    if (this.monitorInterval) {
      clearInterval(this.monitorInterval);
      this.monitorInterval = undefined;
    }
  }

  /**
   * Get monitoring status
   */
  getStatus(): {
    isMonitoring: boolean;
    currentInstances: number;
    totalRules: number;
    enabledRules: number;
    totalEvents: number;
  } {
    return {
      isMonitoring: this.isMonitoring,
      currentInstances: this.currentInstances,
      totalRules: this.rules.size,
      enabledRules: Array.from(this.rules.values()).filter((r) => r.enabled)
        .length,
      totalEvents: this.events.length,
    };
  }

  /**
   * Get statistics
   */
  getStats(): {
    totalScaleUps: number;
    totalScaleDowns: number;
    totalAlerts: number;
    successRate: number;
    avgInstanceCount: number;
  } {
    const scaleUps = this.events.filter((e) => e.action === 'scale_up').length;
    const scaleDowns = this.events.filter((e) => e.action === 'scale_down').length;
    const alerts = this.events.filter((e) => e.action === 'alert').length;
    const successful = this.events.filter((e) => e.success).length;

    const instanceCounts = this.events.map((e) => e.newInstances);
    const avgInstanceCount =
      instanceCounts.length > 0
        ? instanceCounts.reduce((a, b) => a + b, 0) / instanceCounts.length
        : this.currentInstances;

    return {
      totalScaleUps: scaleUps,
      totalScaleDowns: scaleDowns,
      totalAlerts: alerts,
      successRate: this.events.length > 0 ? successful / this.events.length : 1,
      avgInstanceCount,
    };
  }

  /**
   * Clear events
   */
  clearEvents(): void {
    this.events = [];
  }

  /**
   * Reset all rules
   */
  resetRules(): void {
    this.rules.clear();
    this.initializeDefaultRules();
  }
}

export const autoScaleService = new AutoScaleService();
