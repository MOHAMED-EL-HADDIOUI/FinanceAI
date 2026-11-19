/**
 * Performance Routes for Cache & Latency Management
 * Phase 3 Week 1 Day 4
 */

import express from 'express';
import { performanceController } from '../controllers/performance.controller';
import { authMiddleware } from '../middleware/auth.middleware';
import { adminMiddleware } from '../middleware/admin.middleware';

const router = express.Router();

/**
 * Public routes (no auth required)
 */

// Get performance health
router.get('/health', performanceController.getHealth.bind(performanceController));

/**
 * Protected routes (auth required)
 */

// Get performance dashboard
router.get(
  '/dashboard',
  authMiddleware,
  performanceController.getDashboard.bind(performanceController)
);

// Get latency statistics
router.get(
  '/latency/stats/:region?',
  authMiddleware,
  performanceController.getLatencyStats.bind(performanceController)
);

// Get latency summary
router.get(
  '/latency/summary',
  authMiddleware,
  performanceController.getLatencySummary.bind(performanceController)
);

// Get latency alerts
router.get(
  '/latency/alerts',
  authMiddleware,
  performanceController.getLatencyAlerts.bind(performanceController)
);

// Get latency thresholds
router.get(
  '/latency/thresholds',
  authMiddleware,
  performanceController.getLatencyThresholds.bind(performanceController)
);

// Get cache statistics
router.get(
  '/cache/stats',
  authMiddleware,
  performanceController.getCacheStats.bind(performanceController)
);

// Get cache keys
router.get(
  '/cache/keys',
  authMiddleware,
  performanceController.getCacheKeys.bind(performanceController)
);

// Check cache key
router.get(
  '/cache/check/:key',
  authMiddleware,
  performanceController.checkCacheKey.bind(performanceController)
);

// Get cache value
router.get(
  '/cache/:key',
  authMiddleware,
  performanceController.getCacheValue.bind(performanceController)
);

/**
 * Admin routes (admin auth required)
 */

// Measure latency
router.post(
  '/latency/measure',
  authMiddleware,
  adminMiddleware,
  performanceController.measureLatency.bind(performanceController)
);

// Get latency measurements
router.get(
  '/latency/measurements/:region',
  authMiddleware,
  adminMiddleware,
  performanceController.getLatencyMeasurements.bind(performanceController)
);

// Update latency thresholds
router.put(
  '/latency/thresholds',
  authMiddleware,
  adminMiddleware,
  performanceController.updateLatencyThresholds.bind(performanceController)
);

// Clear old latency data
router.post(
  '/latency/clear-old',
  authMiddleware,
  adminMiddleware,
  performanceController.clearOldLatencyData.bind(performanceController)
);

// Set cache value
router.post(
  '/cache',
  authMiddleware,
  adminMiddleware,
  performanceController.setCacheValue.bind(performanceController)
);

// Delete cache value
router.delete(
  '/cache/:key',
  authMiddleware,
  adminMiddleware,
  performanceController.deleteCacheValue.bind(performanceController)
);

// Clear cache
router.post(
  '/cache/clear',
  authMiddleware,
  adminMiddleware,
  performanceController.clearCache.bind(performanceController)
);

// Reset cache statistics
router.post(
  '/cache/stats/reset',
  authMiddleware,
  adminMiddleware,
  performanceController.resetCacheStats.bind(performanceController)
);

export default router;
