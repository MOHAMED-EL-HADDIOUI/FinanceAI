/**
 * Load Balancer Middleware
 * Phase 3 Week 1 Day 6
 */

import { Request, Response, NextFunction } from 'express';
import { container } from 'tsyringe';
import { LoadBalancerService } from '../services/loadbalancer.service';
import { Logger } from '../utils/logger';
import { SESSION_CONFIG } from '../config/loadbalancer.config';
import { v4 as uuidv4 } from 'uuid';

export interface LoadBalancerRequest extends Request {
  backend?: {
    id: string;
    url: string;
    region: string;
  };
  sessionId?: string;
  requestStartTime?: number;
}

/**
 * Load balancer middleware
 */
export function loadBalancerMiddleware() {
  const loadBalancer = container.resolve(LoadBalancerService);
  const logger = container.resolve(Logger);

  return async (
    req: LoadBalancerRequest,
    res: Response,
    next: NextFunction
  ): Promise<void> => {
    try {
      const startTime = Date.now();
      req.requestStartTime = startTime;

      // Get or create session ID
      let sessionId = req.cookies?.[SESSION_CONFIG.cookieName];
      if (!sessionId && SESSION_CONFIG.enabled) {
        sessionId = uuidv4();
      }
      req.sessionId = sessionId;

      // Get country code from headers or IP
      const countryCode = getCountryCode(req);

      // Route request to backend
      const backend = await loadBalancer.routeRequest(
        sessionId,
        countryCode,
        req.user?.id
      );

      // Attach backend info to request
      req.backend = {
        id: backend.id,
        url: backend.url,
        region: backend.region,
      };

      // Set session cookie if new
      if (sessionId && SESSION_CONFIG.enabled && !req.cookies?.[SESSION_CONFIG.cookieName]) {
        res.cookie(SESSION_CONFIG.cookieName, sessionId, {
          maxAge: SESSION_CONFIG.ttl * 1000,
          secure: SESSION_CONFIG.secure,
          httpOnly: SESSION_CONFIG.httpOnly,
          sameSite: SESSION_CONFIG.sameSite,
        });
      }

      // Increment rate limit
      loadBalancer.incrementRateLimit(backend.id);

      // Log routing decision
      logger.debug('Request routed to backend', {
        backendId: backend.id,
        region: backend.region,
        countryCode,
        path: req.path,
      });

      // Track response
      const originalSend = res.send;
      let responseSent = false;

      res.send = function (data: any): Response {
        if (!responseSent) {
          responseSent = true;
          const duration = Date.now() - startTime;
          const success = res.statusCode < 400;

          // Release backend
          loadBalancer.releaseBackend(backend.id, success, duration).catch((error) => {
            logger.error('Error releasing backend', {
              error: error instanceof Error ? error.message : 'Unknown error',
              backendId: backend.id,
            });
          });
        }

        return originalSend.call(this, data);
      };

      next();
    } catch (error) {
      logger.error('Load balancer middleware error', {
        error: error instanceof Error ? error.message : 'Unknown error',
        path: req.path,
      });

      res.status(503).json({
        success: false,
        error: {
          code: 'SERVICE_UNAVAILABLE',
          message: 'No backends available to handle request',
        },
      });
    }
  };
}

/**
 * Get country code from request
 */
function getCountryCode(req: Request): string {
  // Try CloudFlare header
  let country = req.headers['cf-ipcountry'] as string;
  if (country && country !== 'XX') {
    return country;
  }

  // Try other common headers
  country = req.headers['x-country-code'] as string;
  if (country) {
    return country;
  }

  // Default to US if not detected
  return 'US';
}

/**
 * Proxy request to backend
 */
export async function proxyToBackend(
  req: LoadBalancerRequest,
  res: Response
): Promise<void> {
  const logger = container.resolve(Logger);

  if (!req.backend) {
    res.status(500).json({
      success: false,
      error: {
        code: 'NO_BACKEND',
        message: 'No backend assigned to request',
      },
    });
    return;
  }

  try {
    const backendUrl = `${req.backend.url}${req.path}`;
    const queryString = new URLSearchParams(req.query as any).toString();
    const fullUrl = queryString ? `${backendUrl}?${queryString}` : backendUrl;

    // Forward request to backend
    const response = await fetch(fullUrl, {
      method: req.method,
      headers: {
        ...req.headers,
        'x-forwarded-for': req.ip || '',
        'x-forwarded-host': req.hostname,
        'x-forwarded-proto': req.protocol,
        'x-backend-id': req.backend.id,
        'x-backend-region': req.backend.region,
      } as HeadersInit,
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : JSON.stringify(req.body),
      signal: AbortSignal.timeout(30000), // 30 second timeout
    });

    // Forward response
    res.status(response.status);

    // Copy headers
    response.headers.forEach((value, key) => {
      res.setHeader(key, value);
    });

    // Send body
    const body = await response.text();
    res.send(body);
  } catch (error) {
    logger.error('Error proxying to backend', {
      error: error instanceof Error ? error.message : 'Unknown error',
      backendId: req.backend.id,
      path: req.path,
    });

    res.status(502).json({
      success: false,
      error: {
        code: 'BACKEND_ERROR',
        message: 'Error communicating with backend',
      },
    });
  }
}
