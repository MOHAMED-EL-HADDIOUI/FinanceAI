/**
 * Load Balancer Routes
 * Phase 3 Week 1 Day 6
 */

import { Router } from 'express';
import { container } from 'tsyringe';
import { LoadBalancerController } from '../controllers/loadbalancer.controller';
import { authenticate } from '../middleware/auth.middleware';
import { authorize } from '../middleware/authorization.middleware';

const router = Router();
const controller = container.resolve(LoadBalancerController);

/**
 * @route GET /api/loadbalancer/status
 * @desc Get load balancer status
 * @access Admin
 */
router.get(
  '/status',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.getStatus(req, res)
);

/**
 * @route GET /api/loadbalancer/backends
 * @desc Get all backends
 * @access Admin
 */
router.get(
  '/backends',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.getBackends(req, res)
);

/**
 * @route GET /api/loadbalancer/backends/healthy
 * @desc Get healthy backends
 * @access Admin
 */
router.get(
  '/backends/healthy',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.getHealthyBackends(req, res)
);

/**
 * @route GET /api/loadbalancer/backends/:backendId
 * @desc Get backend statistics
 * @access Admin
 */
router.get(
  '/backends/:backendId',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.getBackendStats(req, res)
);

/**
 * @route GET /api/loadbalancer/metrics
 * @desc Get load balancer metrics
 * @access Admin
 */
router.get(
  '/metrics',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.getMetrics(req, res)
);

/**
 * @route DELETE /api/loadbalancer/sessions/:sessionId
 * @desc Clear session
 * @access Admin
 */
router.delete(
  '/sessions/:sessionId',
  authenticate,
  authorize(['admin']),
  (req, res) => controller.clearSession(req, res)
);

/**
 * @route GET /api/loadbalancer/health
 * @desc Health check endpoint
 * @access Public
 */
router.get('/health', (req, res) => controller.healthCheck(req, res));

export default router;
