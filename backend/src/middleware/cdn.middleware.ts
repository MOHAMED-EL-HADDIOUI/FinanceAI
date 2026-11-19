/**
 * CDN Middleware for Multi-Region Content Delivery
 * Phase 3 Week 1 Day 1
 */

import { Request, Response, NextFunction } from 'express';
import { cdnService } from '../services/cdn.service';
import { getCDNConfig, ASSET_CACHE_CONFIG } from '../config/cdn.config';

/**
 * Add CDN headers to response
 */
export function cdnHeadersMiddleware(
  req: Request,
  res: Response,
  next: NextFunction
) {
  const config = getCDNConfig();

  // Add CDN-specific headers
  res.setHeader('X-CDN-Provider', config.provider);
  res.setHeader('X-CDN-Version', '1.0');

  // Add CORS headers for CDN
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS');
  res.setHeader(
    'Access-Control-Allow-Headers',
    'Content-Type, Authorization, X-Requested-With'
  );

  // Add timing headers
  res.setHeader('X-Request-Start', Date.now().toString());

  next();
}

/**
 * Set cache control headers based on content type
 */
export function cacheControlMiddleware(
  req: Request,
  res: Response,
  next: NextFunction
) {
  const originalSend = res.send;

  res.send = function (data: any): Response {
    const contentType = res.getHeader('Content-Type') as string;
    const path = req.path;

    // Determine cache policy
    let cacheControl = 'no-cache';
    let maxAge = 0;

    if (path.startsWith('/api/')) {
      // API endpoints: no cache by default
      cacheControl = 'no-cache, no-store, must-revalidate';
      maxAge = 0;
    } else if (contentType?.includes('text/html')) {
      // HTML: short cache with revalidation
      cacheControl = 'public, max-age=3600, must-revalidate';
      maxAge = 3600;
    } else {
      // Static assets: determine by extension
      const extension = path.substring(path.lastIndexOf('.'));
      const assetType = Object.keys(ASSET_CACHE_CONFIG).find((type) =>
        ASSET_CACHE_CONFIG[
          type as keyof typeof ASSET_CACHE_CONFIG
        ].extensions.includes(extension)
      );

      if (assetType) {
        const config =
          ASSET_CACHE_CONFIG[assetType as keyof typeof ASSET_CACHE_CONFIG];
        maxAge = config.maxAge;
        cacheControl = `public, max-age=${maxAge}, immutable`;
      }
    }

    // Set cache headers
    if (!res.getHeader('Cache-Control')) {
      res.setHeader('Cache-Control', cacheControl);
    }

    // Add ETag if not present
    if (!res.getHeader('ETag') && data) {
      const etag = generateETag(data);
      res.setHeader('ETag', etag);
    }

    // Handle ETag validation
    const clientETag = req.headers['if-none-match'];
    if (clientETag && clientETag === res.getHeader('ETag')) {
      res.status(304);
      return originalSend.call(res, '');
    }

    return originalSend.call(res, data);
  };

  next();
}

/**
 * Detect client region and add to request
 */
export function regionDetectionMiddleware(
  req: Request,
  res: Response,
  next: NextFunction
) {
  // Get client IP
  const clientIp =
    (req.headers['x-forwarded-for'] as string)?.split(',')[0].trim() ||
    (req.headers['x-real-ip'] as string) ||
    req.socket.remoteAddress ||
    '';

  // Get CloudFlare headers if available
  const cfCountry = req.headers['cf-ipcountry'] as string;
  const cfLatitude = parseFloat(req.headers['cf-iplat itude'] as string);
  const cfLongitude = parseFloat(req.headers['cf-iplongitude'] as string);

  // Determine optimal region
  const region = cdnService.getOptimalRegion(
    clientIp,
    cfCountry,
    !isNaN(cfLatitude) && !isNaN(cfLongitude)
      ? { latitude: cfLatitude, longitude: cfLongitude }
      : undefined
  );

  // Add region info to request
  (req as any).cdnRegion = region;
  (req as any).clientIp = clientIp;
  (req as any).clientCountry = cfCountry || 'US';

  // Add region header to response
  res.setHeader('X-CDN-Region', region.id);
  res.setHeader('X-Client-Country', cfCountry || 'US');

  next();
}

/**
 * Compress response if supported
 */
export function compressionMiddleware(
  req: Request,
  res: Response,
  next: NextFunction
) {
  const acceptEncoding = req.headers['accept-encoding'] || '';

  // Check if client supports compression
  if (!acceptEncoding.includes('gzip') && !acceptEncoding.includes('br')) {
    return next();
  }

  // Check if content should be compressed
  const contentType = res.getHeader('Content-Type') as string;
  const shouldCompress =
    contentType?.includes('text/') ||
    contentType?.includes('application/json') ||
    contentType?.includes('application/javascript') ||
    contentType?.includes('application/xml');

  if (shouldCompress) {
    // Prefer Brotli over gzip
    if (acceptEncoding.includes('br')) {
      res.setHeader('Content-Encoding', 'br');
    } else if (acceptEncoding.includes('gzip')) {
      res.setHeader('Content-Encoding', 'gzip');
    }

    res.setHeader('Vary', 'Accept-Encoding');
  }

  next();
}

/**
 * Generate ETag from content
 */
function generateETag(content: any): string {
  const crypto = require('crypto');
  const data =
    typeof content === 'string'
      ? content
      : Buffer.isBuffer(content)
      ? content
      : JSON.stringify(content);

  return `"${crypto.createHash('md5').update(data).digest('hex')}"`;
}

/**
 * Add timing information to response
 */
export function timingMiddleware(
  req: Request,
  res: Response,
  next: NextFunction
) {
  const startTime = Date.now();

  res.on('finish', () => {
    const duration = Date.now() - startTime;
    res.setHeader('X-Response-Time', `${duration}ms`);
    res.setHeader('Server-Timing', `total;dur=${duration}`);
  });

  next();
}

/**
 * CDN middleware stack
 */
export function cdnMiddleware() {
  return [
    cdnHeadersMiddleware,
    regionDetectionMiddleware,
    cacheControlMiddleware,
    compressionMiddleware,
    timingMiddleware,
  ];
}
