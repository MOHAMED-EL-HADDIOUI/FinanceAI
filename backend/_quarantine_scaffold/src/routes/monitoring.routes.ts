/**
 * Monitoring Routes for Metrics & Auto-Scaling
 * Phase 3 Week 1 Day 5
 */

import express from 'express';
import { monitoringController } from '../controllers/monitoring.controller';
import { authMiddleware } from '../middleware/auth.middleware';
import { adminMiddleware } from '../middleware/admin.middleware';

const router = express.Router();

/**
 * Public routes (no auth required)
 */

// Get Prometheus metrics
router.get('/metrics', monitoringController.getMetrics.bind(monitoringController));

/**
 * Protected routes (auth required)
 */

// Get metrics as JSON
router.get(
  '/metrics/json',
  authMiddleware,
  monitoringController.getMetricsJSON.bind(monitoringController)
);

// Get metrics statistics
router.get(
  '/metrics/stats',
  authMiddleware,
  monitoringController.getMetricsStats.bind(monitoringController)
);

// Get scaling rules
router.get(
  '/scaling/rules',
  authMiddleware,
  monitoringController.getScalingRules.bind(monitoringController)
);

// Get scaling rule
router.get(
  '/scaling/rules/:ruleId',
  authMiddleware,
  monitoringController.getScalingRule.bind(monitoringController)
);

// Get scaling events
router.get(
  '/scaling/events',
  authMiddleware,
  monitoringController.getScalingEvents.bind(monitoringController)
);

// Get capacity plan
router.get(
  '/scaling/capacity',
  authMiddleware,
  monitoringController.getCapacityPlan.bind(monitoringController)
);

// Get auto-scaling status
router.get(
  '/scaling/status',
  authMiddleware,
  monitoringController.getAutoScalingStatus.bind(monitoringController)
);

// Get auto-scaling statistics
router.get(
  '/scaling/stats',
  authMiddleware,
  monitoringController.getAutoScalingStats.bind(monitoringController)
);

/**
 * Admin routes (admin auth required)
 */

// Reset metrics
router.post(
  '/metrics/reset',
  authMiddleware,
  adminMiddleware,
  monitoringController.resetMetrics.bind(monitoringController)
);

// Create scaling rule
router.post(
  '/scaling/rules',
  authMiddleware,
  adminMiddleware,
  monitoringController.createScalingRule.bind(monitoringController)
);

// Update scaling rule
router.put(
  '/scaling/rules/:ruleId',
  authMiddleware,
  adminMiddleware,
  monitoringController.updateScalingRule.bind(monitoringController)
);

// Delete scaling rule
router.delete(
  '/scaling/rules/:ruleId',
  authMiddleware,
  adminMiddleware,
  monitoringController.deleteScalingRule.bind(monitoringController)
);

// Toggle scaling rule
router.patch(
  '/scaling/rules/:ruleId/toggle',
  authMiddleware,
  adminMiddleware,
  monitoringController.toggleScalingRule.bind(monitoringController)
);

// Evaluate scaling rules manually
router.post(
  '/scaling/evaluate',
  authMiddleware,
  adminMiddleware,
  monitoringController.evaluateRules.bind(monitoringController)
);

// Start auto-scaling monitoring
router.post(
  '/scaling/start',
  authMiddleware,
  adminMiddleware,
  monitoringController.startMonitoring.bind(monitoringController)
);

// Stop auto-scaling monitoring
router.post(
  '/scaling/stop',
  authMiddleware,
  adminMiddleware,
  monitoringController.stopMonitoring.bind(monitoringController)
);

// Clear scaling events
router.post(
  '/scaling/events/clear',
  authMiddleware,
  adminMiddleware,
  monitoringController.clearEvents.bind(monitoringController)
);

// Reset scaling rules to defaults
router.post(
  '/scaling/rules/reset',
  authMiddleware,
  adminMiddleware,
  monitoringController.resetRules.bind(monitoringController)
);

export default router;
