/**
 * Main Application Entry Point
 * FinanceAI Backend Server with Load Balancer
 */

import 'reflect-metadata';
import express, { Application } from 'express';
import cors from 'cors';
import helmet from 'helmet';
import cookieParser from 'cookie-parser';
import { container } from 'tsyringe';
import { Logger } from './utils/logger';
import { initializeLoadBalancer } from './scripts/init-loadbalancer';
import { loadBalancerMiddleware } from './middleware/loadbalancer.middleware';

// Import routes
import loadbalancerRoutes from './routes/loadbalancer.routes';

// Configuration
const PORT = process.env.PORT || 3000;
const NODE_ENV = process.env.NODE_ENV || 'development';

/**
 * Create and configure Express application
 */
function createApp(): Application {
  const app = express();

  // Security middleware
  app.use(helmet());
  app.use(
    cors({
      origin: process.env.FRONTEND_URL || 'http://localhost:3001',
      credentials: true,
    })
  );

  // Body parsing middleware
  app.use(express.json({ limit: '10mb' }));
  app.use(express.urlencoded({ extended: true, limit: '10mb' }));
  app.use(cookieParser());

  // Load balancer middleware (apply to all routes)
  if (process.env.LOAD_BALANCER_ENABLED === 'true') {
    app.use(loadBalancerMiddleware());
  }

  // Health check endpoint (before routes)
  app.get('/health', (req, res) => {
    res.json({
      success: true,
      data: {
        status: 'healthy',
        timestamp: new Date().toISOString(),
        environment: NODE_ENV,
      },
    });
  });

  // API Routes
  app.use('/api/loadbalancer', loadbalancerRoutes);

  // TODO: Add other routes here
  // app.use('/api/auth', authRoutes);
  // app.use('/api/transactions', transactionRoutes);
  // app.use('/api/budgets', budgetRoutes);
  // etc.

  // 404 handler
  app.use((req, res) => {
    res.status(404).json({
      success: false,
      error: {
        code: 'NOT_FOUND',
        message: 'Resource not found',
      },
    });
  });

  // Error handler
  app.use(
    (
      err: Error,
      req: express.Request,
      res: express.Response,
      next: express.NextFunction
    ) => {
      const logger = container.resolve(Logger);
      logger.error('Unhandled error', {
        error: err.message,
        stack: err.stack,
        path: req.path,
      });

      res.status(500).json({
        success: false,
        error: {
          code: 'INTERNAL_ERROR',
          message:
            NODE_ENV === 'production'
              ? 'Internal server error'
              : err.message,
        },
      });
    }
  );

  return app;
}

/**
 * Start the server
 */
async function start(): Promise<void> {
  const logger = container.resolve(Logger);

  try {
    logger.info('Starting FinanceAI server...', {
      environment: NODE_ENV,
      port: PORT,
    });

    // Initialize load balancer if enabled
    if (process.env.LOAD_BALANCER_ENABLED === 'true') {
      await initializeLoadBalancer();
      logger.info('Load balancer initialized');
    } else {
      logger.info('Load balancer disabled');
    }

    // Create Express app
    const app = createApp();

    // Start server
    const server = app.listen(PORT, () => {
      logger.info(`Server listening on port ${PORT}`, {
        environment: NODE_ENV,
        url: `http://localhost:${PORT}`,
      });
    });

    // Graceful shutdown
    const shutdown = async () => {
      logger.info('Received shutdown signal, closing server...');

      server.close(async () => {
        logger.info('HTTP server closed');

        // Cleanup resources
        if (process.env.LOAD_BALANCER_ENABLED === 'true') {
          const { LoadBalancerService } = await import(
            './services/loadbalancer.service'
          );
          const loadBalancer = container.resolve(LoadBalancerService);
          await loadBalancer.shutdown();
          logger.info('Load balancer shutdown complete');
        }

        logger.info('Shutdown complete');
        process.exit(0);
      });

      // Force shutdown after 10 seconds
      setTimeout(() => {
        logger.error('Forced shutdown after timeout');
        process.exit(1);
      }, 10000);
    };

    process.on('SIGTERM', shutdown);
    process.on('SIGINT', shutdown);
  } catch (error) {
    logger.error('Failed to start server', {
      error: error instanceof Error ? error.message : 'Unknown error',
    });
    process.exit(1);
  }
}

// Start the server
if (require.main === module) {
  start();
}

export { createApp, start };
