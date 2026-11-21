/**
 * CDN Service for Multi-Region Content Delivery
 * Phase 3 Week 1 Day 1
 */

import axios from 'axios';
import * as crypto from 'crypto';
import {
  getCDNConfig,
  getRegionByCountry,
  getNearestRegion,
  CLOUDFLARE_CONFIG,
  CLOUDFRONT_CONFIG,
  ASSET_CACHE_CONFIG,
  CDNRegion,
} from '../config/cdn.config';

export interface CDNUploadOptions {
  path: string;
  buffer: Buffer;
  contentType: string;
  region?: string;
  cache?: {
    ttl?: number;
    maxAge?: number;
  };
  metadata?: Record<string, string>;
}

export interface CDNUploadResult {
  url: string;
  cdnUrl: string;
  region: string;
  etag: string;
  size: number;
}

export interface CDNPurgeOptions {
  paths?: string[];
  tags?: string[];
  everything?: boolean;
}

export interface CDNStatsResult {
  requests: number;
  bandwidth: number; // bytes
  cacheHitRate: number; // 0-1
  errors: number;
  regions: Record<string, { requests: number; bandwidth: number }>;
}

export class CDNService {
  private config = getCDNConfig();

  /**
   * Upload asset to CDN
   */
  async uploadAsset(options: CDNUploadOptions): Promise<CDNUploadResult> {
    const { path, buffer, contentType, region, cache, metadata } = options;

    // Determine target region
    const targetRegion =
      region || this.config.routing.fallback.region || 'us-east';

    // Generate ETag
    const etag = this.generateETag(buffer);

    // Upload based on provider
    if (this.config.provider === 'cloudflare') {
      return this.uploadToCloudflare(path, buffer, contentType, etag, cache);
    } else if (this.config.provider === 'cloudfront') {
      return this.uploadToCloudFront(path, buffer, contentType, etag, cache);
    }

    throw new Error(`Unsupported CDN provider: ${this.config.provider}`);
  }

  /**
   * Upload to CloudFlare R2
   */
  private async uploadToCloudflare(
    path: string,
    buffer: Buffer,
    contentType: string,
    etag: string,
    cache?: { ttl?: number; maxAge?: number }
  ): Promise<CDNUploadResult> {
    const { apiUrl, accountId, apiToken } = CLOUDFLARE_CONFIG;

    // Determine cache TTL
    const extension = path.substring(path.lastIndexOf('.'));
    const assetType = Object.keys(ASSET_CACHE_CONFIG).find((type) =>
      ASSET_CACHE_CONFIG[type as keyof typeof ASSET_CACHE_CONFIG].extensions.includes(
        extension
      )
    );
    const cacheTTL =
      cache?.ttl ||
      (assetType
        ? ASSET_CACHE_CONFIG[assetType as keyof typeof ASSET_CACHE_CONFIG].ttl
        : this.config.cachePolicy.static.ttl);

    try {
      // Upload to R2 (CloudFlare object storage)
      const uploadUrl = `${apiUrl}/accounts/${accountId}/r2/buckets/financeai-assets/objects/${path}`;

      await axios.put(uploadUrl, buffer, {
        headers: {
          Authorization: `Bearer ${apiToken}`,
          'Content-Type': contentType,
          'Cache-Control': `public, max-age=${cacheTTL}`,
          ETag: etag,
        },
      });

      return {
        url: `https://assets.financeai.com/${path}`,
        cdnUrl: `https://cdn.financeai.com/${path}`,
        region: 'cloudflare-global',
        etag,
        size: buffer.length,
      };
    } catch (error) {
      console.error('CloudFlare upload error:', error);
      throw new Error('Failed to upload to CloudFlare CDN');
    }
  }

  /**
   * Upload to AWS CloudFront (S3)
   */
  private async uploadToCloudFront(
    path: string,
    buffer: Buffer,
    contentType: string,
    etag: string,
    cache?: { ttl?: number; maxAge?: number }
  ): Promise<CDNUploadResult> {
    const { region } = CLOUDFRONT_CONFIG;

    // Determine cache TTL
    const extension = path.substring(path.lastIndexOf('.'));
    const assetType = Object.keys(ASSET_CACHE_CONFIG).find((type) =>
      ASSET_CACHE_CONFIG[type as keyof typeof ASSET_CACHE_CONFIG].extensions.includes(
        extension
      )
    );
    const cacheTTL =
      cache?.ttl ||
      (assetType
        ? ASSET_CACHE_CONFIG[assetType as keyof typeof ASSET_CACHE_CONFIG].ttl
        : this.config.cachePolicy.static.ttl);

    try {
      // Upload to S3 (simplified, in production use AWS SDK)
      const bucket = process.env.S3_BUCKET || 'financeai-assets';
      const s3Url = `https://${bucket}.s3.${region}.amazonaws.com/${path}`;

      // In production, use AWS SDK v3:
      // const s3Client = new S3Client({ region });
      // await s3Client.send(new PutObjectCommand({ ... }));

      console.log(`Would upload to S3: ${s3Url}`);

      return {
        url: s3Url,
        cdnUrl: `https://cdn.financeai.com/${path}`,
        region: region,
        etag,
        size: buffer.length,
      };
    } catch (error) {
      console.error('CloudFront upload error:', error);
      throw new Error('Failed to upload to CloudFront CDN');
    }
  }

  /**
   * Generate CDN URL for asset
   */
  generateCDNUrl(path: string, region?: string): string {
    if (region) {
      const regionConfig = this.config.regions.find((r) => r.id === region);
      if (regionConfig) {
        return `https://${regionConfig.endpoint}/${path}`;
      }
    }

    // Return global CDN URL
    return `https://cdn.financeai.com/${path}`;
  }

  /**
   * Generate signed URL (for private assets)
   */
  generateSignedUrl(
    path: string,
    expiresIn: number = 3600
  ): { url: string; expiresAt: Date } {
    const expiresAt = new Date(Date.now() + expiresIn * 1000);
    const signature = this.signUrl(path, expiresAt);

    const url = `${this.generateCDNUrl(path)}?expires=${expiresAt.getTime()}&signature=${signature}`;

    return { url, expiresAt };
  }

  /**
   * Sign URL with secret key
   */
  private signUrl(path: string, expiresAt: Date): string {
    const secret = process.env.CDN_SIGNING_SECRET || 'default-secret';
    const message = `${path}:${expiresAt.getTime()}`;

    return crypto.createHmac('sha256', secret).update(message).digest('hex');
  }

  /**
   * Purge CDN cache
   */
  async purgeCa che(options: CDNPurgeOptions): Promise<boolean> {
    if (this.config.provider === 'cloudflare') {
      return this.purgeCloudflare(options);
    } else if (this.config.provider === 'cloudfront') {
      return this.purgeCloudFront(options);
    }

    throw new Error(`Unsupported CDN provider: ${this.config.provider}`);
  }

  /**
   * Purge CloudFlare cache
   */
  private async purgeCloudflare(options: CDNPurgeOptions): Promise<boolean> {
    const { apiUrl, zoneId, apiToken } = CLOUDFLARE_CONFIG;

    try {
      const purgeUrl = `${apiUrl}/zones/${zoneId}/purge_cache`;

      const payload: any = {};

      if (options.everything) {
        payload.purge_everything = true;
      } else if (options.paths && options.paths.length > 0) {
        payload.files = options.paths.map(
          (path) => `https://cdn.financeai.com${path}`
        );
      } else if (options.tags && options.tags.length > 0) {
        payload.tags = options.tags;
      }

      await axios.post(purgeUrl, payload, {
        headers: {
          Authorization: `Bearer ${apiToken}`,
          'Content-Type': 'application/json',
        },
      });

      return true;
    } catch (error) {
      console.error('CloudFlare purge error:', error);
      return false;
    }
  }

  /**
   * Purge CloudFront cache
   */
  private async purgeCloudFront(options: CDNPurgeOptions): Promise<boolean> {
    const { distributionId } = CLOUDFRONT_CONFIG;

    try {
      // In production, use AWS SDK v3:
      // const cloudfront = new CloudFrontClient({ region });
      // await cloudfront.send(new CreateInvalidationCommand({ ... }));

      console.log(
        `Would purge CloudFront distribution: ${distributionId}`,
        options
      );

      return true;
    } catch (error) {
      console.error('CloudFront purge error:', error);
      return false;
    }
  }

  /**
   * Get CDN statistics
   */
  async getStats(startDate: Date, endDate: Date): Promise<CDNStatsResult> {
    if (this.config.provider === 'cloudflare') {
      return this.getCloudflareStats(startDate, endDate);
    } else if (this.config.provider === 'cloudfront') {
      return this.getCloudFrontStats(startDate, endDate);
    }

    throw new Error(`Unsupported CDN provider: ${this.config.provider}`);
  }

  /**
   * Get CloudFlare analytics
   */
  private async getCloudflareStats(
    startDate: Date,
    endDate: Date
  ): Promise<CDNStatsResult> {
    const { apiUrl, zoneId, apiToken } = CLOUDFLARE_CONFIG;

    try {
      const analyticsUrl = `${apiUrl}/zones/${zoneId}/analytics/dashboard`;

      const response = await axios.get(analyticsUrl, {
        params: {
          since: startDate.toISOString(),
          until: endDate.toISOString(),
        },
        headers: {
          Authorization: `Bearer ${apiToken}`,
        },
      });

      const data = response.data.result.totals;

      return {
        requests: data.requests.all,
        bandwidth: data.bandwidth.all,
        cacheHitRate: data.requests.cached / data.requests.all,
        errors: data.requests.http_status_5xx + data.requests.http_status_4xx,
        regions: {}, // CloudFlare provides global stats
      };
    } catch (error) {
      console.error('CloudFlare stats error:', error);
      throw new Error('Failed to fetch CloudFlare stats');
    }
  }

  /**
   * Get CloudFront statistics
   */
  private async getCloudFrontStats(
    startDate: Date,
    endDate: Date
  ): Promise<CDNStatsResult> {
    // In production, use AWS SDK v3:
    // const cloudwatch = new CloudWatchClient({ region });
    // await cloudwatch.send(new GetMetricStatisticsCommand({ ... }));

    console.log('Would fetch CloudFront stats:', { startDate, endDate });

    return {
      requests: 0,
      bandwidth: 0,
      cacheHitRate: 0,
      errors: 0,
      regions: {},
    };
  }

  /**
   * Get optimal region for client
   */
  getOptimalRegion(
    clientIp: string,
    countryCode?: string,
    coordinates?: { latitude: number; longitude: number }
  ): CDNRegion {
    // Priority: coordinates > country > fallback
    if (coordinates) {
      return getNearestRegion(coordinates.latitude, coordinates.longitude);
    }

    if (countryCode) {
      const region = getRegionByCountry(countryCode);
      if (region && region.isActive) {
        return region;
      }
    }

    // Fallback to default region
    return this.config.regions.find(
      (r) => r.id === this.config.routing.fallback.region
    )!;
  }

  /**
   * Generate ETag from buffer
   */
  private generateETag(buffer: Buffer): string {
    return crypto.createHash('md5').update(buffer).digest('hex');
  }

  /**
   * Validate ETag
   */
  validateETag(buffer: Buffer, etag: string): boolean {
    return this.generateETag(buffer) === etag;
  }
}

export const cdnService = new CDNService();
