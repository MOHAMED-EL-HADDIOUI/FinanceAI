/**
 * Monitoring Controller for Metrics & Auto-Scaling
 * Phase 3 Week 1 Day 5
 */

import { Request, Response } from 'express';
import { metricsService } from '../services/metrics.service';
import { autoScaleService } from '../services/autoscale.service';

export class MonitoringController {
  /**
   * Get Prometheus metrics
   */
  async getMetrics(req: Request, res: Response): Promise<void> {
    try {
      const prometheusFormat = metricsService.exportPrometheus();

      res.setHeader('Content-Type', 'text/plain; version=0.0.4');
      res.send(prometheusFormat);
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to export metrics',
      });
    }
  }

  /**
   * Get metrics as JSON
   */
  async getMetricsJSON(req: Request, res: Response): Promise<void> {
    try {
      const metrics = metricsService.getAllMetrics();

      res.json({
        success: true,
        data: {
          counters: Object.fromEntries(metrics.counters),
          gauges: Object.fromEntries(metrics.gauges),
          histograms: Object.fromEntries(metrics.histograms),
          summaries: Object.fromEntries(metrics.summaries),
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get metrics',
      });
    }
  }

  /**
   * Get metrics statistics
   */
  async getMetricsStats(req: Request, res: Response): Promise<void> {
    try {
      const stats = metricsService.getStats();

      res.json({
        success: true,
        data: stats,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get metrics statistics',
      });
    }
  }

  /**
   * Reset metrics
   */
  async resetMetrics(req: Request, res: Response): Promise<void> {
    try {
      metricsService.reset();

      res.json({
        success: true,
        message: 'Metrics reset successfully',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to reset metrics',
      });
    }
  }

  /**
   * Get scaling rules
   */
  async getScalingRules(req: Request, res: Response): Promise<void> {
    try {
      const rules = autoScaleService.getRules();

      res.json({
        success: true,
        data: rules,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get scaling rules',
      });
    }
  }

  /**
   * Get scaling rule
   */
  async getScalingRule(req: Request, res: Response): Promise<void> {
    try {
      const { ruleId } = req.params;
      const rule = autoScaleService.getRule(ruleId);

      if (!rule) {
        res.status(404).json({
          success: false,
          error: 'Scaling rule not found',
        });
        return;
      }

      res.json({
        success: true,
        data: rule,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get scaling rule',
      });
    }
  }

  /**
   * Create scaling rule
   */
  async createScalingRule(req: Request, res: Response): Promise<void> {
    try {
      const rule = req.body;

      if (!rule.id || !rule.metric || !rule.threshold || !rule.action) {
        res.status(400).json({
          success: false,
          error: 'Missing required fields',
        });
        return;
      }

      autoScaleService.addRule(rule);

      res.json({
        success: true,
        message: 'Scaling rule created',
        data: rule,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to create scaling rule',
      });
    }
  }

  /**
   * Update scaling rule
   */
  async updateScalingRule(req: Request, res: Response): Promise<void> {
    try {
      const { ruleId } = req.params;
      const updates = req.body;

      const success = autoScaleService.updateRule(ruleId, updates);

      if (!success) {
        res.status(404).json({
          success: false,
          error: 'Scaling rule not found',
        });
        return;
      }

      res.json({
        success: true,
        message: 'Scaling rule updated',
        data: autoScaleService.getRule(ruleId),
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to update scaling rule',
      });
    }
  }

  /**
   * Delete scaling rule
   */
  async deleteScalingRule(req: Request, res: Response): Promise<void> {
    try {
      const { ruleId } = req.params;

      const success = autoScaleService.deleteRule(ruleId);

      if (!success) {
        res.status(404).json({
          success: false,
          error: 'Scaling rule not found',
        });
        return;
      }

      res.json({
        success: true,
        message: 'Scaling rule deleted',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to delete scaling rule',
      });
    }
  }

  /**
   * Toggle scaling rule
   */
  async toggleScalingRule(req: Request, res: Response): Promise<void> {
    try {
      const { ruleId } = req.params;
      const { enabled } = req.body;

      if (typeof enabled !== 'boolean') {
        res.status(400).json({
          success: false,
          error: 'enabled field must be boolean',
        });
        return;
      }

      const success = autoScaleService.toggleRule(ruleId, enabled);

      if (!success) {
        res.status(404).json({
          success: false,
          error: 'Scaling rule not found',
        });
        return;
      }

      res.json({
        success: true,
        message: `Scaling rule ${enabled ? 'enabled' : 'disabled'}`,
        data: autoScaleService.getRule(ruleId),
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to toggle scaling rule',
      });
    }
  }

  /**
   * Evaluate scaling rules
   */
  async evaluateRules(req: Request, res: Response): Promise<void> {
    try {
      const events = await autoScaleService.evaluateRules();

      res.json({
        success: true,
        message: 'Rules evaluated',
        data: {
          eventsGenerated: events.length,
          events,
        },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to evaluate rules',
      });
    }
  }

  /**
   * Get scaling events
   */
  async getScalingEvents(req: Request, res: Response): Promise<void> {
    try {
      const { limit, ruleId } = req.query;

      const events = ruleId
        ? autoScaleService.getEventsByRule(
            ruleId as string,
            limit ? parseInt(limit as string) : undefined
          )
        : autoScaleService.getEvents(limit ? parseInt(limit as string) : undefined);

      res.json({
        success: true,
        data: events,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get scaling events',
      });
    }
  }

  /**
   * Get capacity plan
   */
  async getCapacityPlan(req: Request, res: Response): Promise<void> {
    try {
      const plan = await autoScaleService.getCapacityPlan();

      res.json({
        success: true,
        data: plan,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get capacity plan',
      });
    }
  }

  /**
   * Get auto-scaling status
   */
  async getAutoScalingStatus(req: Request, res: Response): Promise<void> {
    try {
      const status = autoScaleService.getStatus();

      res.json({
        success: true,
        data: status,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get auto-scaling status',
      });
    }
  }

  /**
   * Get auto-scaling statistics
   */
  async getAutoScalingStats(req: Request, res: Response): Promise<void> {
    try {
      const stats = autoScaleService.getStats();

      res.json({
        success: true,
        data: stats,
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to get auto-scaling statistics',
      });
    }
  }

  /**
   * Start auto-scaling monitoring
   */
  async startMonitoring(req: Request, res: Response): Promise<void> {
    try {
      const { intervalSeconds = 60 } = req.body;

      autoScaleService.startMonitoring(intervalSeconds);

      res.json({
        success: true,
        message: 'Auto-scaling monitoring started',
        data: { intervalSeconds },
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to start monitoring',
      });
    }
  }

  /**
   * Stop auto-scaling monitoring
   */
  async stopMonitoring(req: Request, res: Response): Promise<void> {
    try {
      autoScaleService.stopMonitoring();

      res.json({
        success: true,
        message: 'Auto-scaling monitoring stopped',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to stop monitoring',
      });
    }
  }

  /**
   * Clear scaling events
   */
  async clearEvents(req: Request, res: Response): Promise<void> {
    try {
      autoScaleService.clearEvents();

      res.json({
        success: true,
        message: 'Scaling events cleared',
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to clear events',
      });
    }
  }

  /**
   * Reset scaling rules to defaults
   */
  async resetRules(req: Request, res: Response): Promise<void> {
    try {
      autoScaleService.resetRules();

      res.json({
        success: true,
        message: 'Scaling rules reset to defaults',
        data: autoScaleService.getRules(),
      });
    } catch (error) {
      res.status(500).json({
        success: false,
        error: 'Failed to reset rules',
      });
    }
  }
}

export const monitoringController = new MonitoringController();
