/**
 * CDN Routes for Multi-Region Management
 * Phase 3 Week 1 Day 2
 */

import express from 'express';
import multer from 'multer';
import { cdnController } from '../controllers/cdn.controller';
import { authMiddleware } from '../middleware/auth.middleware';
import { adminMiddleware } from '../middleware/admin.middleware';

const router = express.Router();

// Configure multer for file uploads
const upload = multer({
  storage: multer.memoryStorage(),
  limits: {
    fileSize: 50 * 1024 * 1024, // 50MB
  },
});

/**
 * Public routes (no auth required)
 */

// Get CDN configuration
router.get('/config', cdnController.getConfig.bind(cdnController));

// Get optimal region for client
router.get('/region/optimal', cdnController.getOptimalRegion.bind(cdnController));

// Lookup IP location
router.get('/ip/lookup', cdnController.lookupIP.bind(cdnController));

/**
 * Protected routes (auth required)
 */

// Generate CDN URL
router.post(
  '/url/generate',
  authMiddleware,
  cdnController.generateUrl.bind(cdnController)
);

// Get region health
router.get(
  '/health/:regionId?',
  authMiddleware,
  cdnController.getRegionHealth.bind(cdnController)
);

// Get health summary
router.get(
  '/health-summary',
  authMiddleware,
  cdnController.getHealthSummary.bind(cdnController)
);

/**
 * Admin routes (admin auth required)
 */

// Upload asset
router.post(
  '/upload',
  authMiddleware,
  adminMiddleware,
  upload.single('file'),
  cdnController.uploadAsset.bind(cdnController)
);

// Purge cache
router.post(
  '/cache/purge',
  authMiddleware,
  adminMiddleware,
  cdnController.purgeCache.bind(cdnController)
);

// Get CDN statistics
router.get(
  '/stats',
  authMiddleware,
  adminMiddleware,
  cdnController.getStats.bind(cdnController)
);

// Get routing metrics
router.get(
  '/routing/metrics',
  authMiddleware,
  adminMiddleware,
  cdnController.getRoutingMetrics.bind(cdnController)
);

// Reset routing metrics
router.post(
  '/routing/metrics/reset',
  authMiddleware,
  adminMiddleware,
  cdnController.resetMetrics.bind(cdnController)
);

// Get health check history
router.get(
  '/health/:regionId/history',
  authMiddleware,
  adminMiddleware,
  cdnController.getHealthHistory.bind(cdnController)
);

// Force health check
router.post(
  '/health/:regionId/check',
  authMiddleware,
  adminMiddleware,
  cdnController.forceHealthCheck.bind(cdnController)
);

// Get health check service status
router.get(
  '/service/status',
  authMiddleware,
  adminMiddleware,
  cdnController.getServiceStatus.bind(cdnController)
);

export default router;
