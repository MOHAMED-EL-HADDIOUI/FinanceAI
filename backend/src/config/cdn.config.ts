/**
 * CDN Configuration for Multi-Region Content Delivery
 * Phase 3 Week 1 Day 1
 */

export interface CDNRegion {
  id: string;
  name: string;
  code: string; // ISO 3166-1 alpha-2
  endpoint: string;
  latitude: number;
  longitude: number;
  countries: string[];
  isActive: boolean;
}

export interface CDNConfig {
  provider: 'cloudflare' | 'cloudfront' | 'fastly' | 'akamai';
  regions: CDNRegion[];
  cachePolicy: CachePolicy;
  purgeStrategy: PurgeStrategy;
  routing: RoutingConfig;
}

export interface CachePolicy {
  static: {
    ttl: number; // seconds
    maxAge: number;
    staleWhileRevalidate: number;
  };
  dynamic: {
    ttl: number;
    maxAge: number;
    staleIfError: number;
  };
  api: {
    ttl: number;
    bypassPaths: string[];
  };
}

export interface PurgeStrategy {
  auto: boolean;
  onDeploy: boolean;
  onContentUpdate: boolean;
  patterns: string[];
}

export interface RoutingConfig {
  strategy: 'latency' | 'geo' | 'weighted' | 'failover';
  healthCheck: {
    enabled: boolean;
    interval: number;
    timeout: number;
    unhealthyThreshold: number;
  };
  fallback: {
    enabled: boolean;
    region: string;
  };
}

/**
 * Global CDN regions configuration
 */
export const CDN_REGIONS: CDNRegion[] = [
  {
    id: 'us-east',
    name: 'US East (Virginia)',
    code: 'US',
    endpoint: 'us-east.cdn.financeai.com',
    latitude: 37.4316,
    longitude: -78.6569,
    countries: ['US', 'CA'],
    isActive: true,
  },
  {
    id: 'us-west',
    name: 'US West (Oregon)',
    code: 'US',
    endpoint: 'us-west.cdn.financeai.com',
    latitude: 45.5234,
    longitude: -122.6762,
    countries: ['US', 'CA', 'MX'],
    isActive: true,
  },
  {
    id: 'eu-west',
    name: 'Europe West (Ireland)',
    code: 'IE',
    endpoint: 'eu-west.cdn.financeai.com',
    latitude: 53.3498,
    longitude: -6.2603,
    countries: ['IE', 'GB', 'FR', 'DE', 'ES', 'IT', 'NL', 'BE', 'PT'],
    isActive: true,
  },
  {
    id: 'eu-central',
    name: 'Europe Central (Frankfurt)',
    code: 'DE',
    endpoint: 'eu-central.cdn.financeai.com',
    latitude: 50.1109,
    longitude: 8.6821,
    countries: ['DE', 'AT', 'CH', 'PL', 'CZ'],
    isActive: true,
  },
  {
    id: 'asia-southeast',
    name: 'Asia Southeast (Singapore)',
    code: 'SG',
    endpoint: 'asia-southeast.cdn.financeai.com',
    latitude: 1.3521,
    longitude: 103.8198,
    countries: ['SG', 'MY', 'TH', 'ID', 'VN', 'PH'],
    isActive: true,
  },
  {
    id: 'asia-northeast',
    name: 'Asia Northeast (Tokyo)',
    code: 'JP',
    endpoint: 'asia-northeast.cdn.financeai.com',
    latitude: 35.6762,
    longitude: 139.6503,
    countries: ['JP', 'KR', 'TW'],
    isActive: true,
  },
  {
    id: 'asia-south',
    name: 'Asia South (Mumbai)',
    code: 'IN',
    endpoint: 'asia-south.cdn.financeai.com',
    latitude: 19.0760,
    longitude: 72.8777,
    countries: ['IN', 'PK', 'BD', 'LK'],
    isActive: true,
  },
  {
    id: 'aus-southeast',
    name: 'Australia Southeast (Sydney)',
    code: 'AU',
    endpoint: 'aus-southeast.cdn.financeai.com',
    latitude: -33.8688,
    longitude: 151.2093,
    countries: ['AU', 'NZ'],
    isActive: true,
  },
  {
    id: 'sa-east',
    name: 'South America East (São Paulo)',
    code: 'BR',
    endpoint: 'sa-east.cdn.financeai.com',
    latitude: -23.5505,
    longitude: -46.6333,
    countries: ['BR', 'AR', 'CL', 'CO', 'PE'],
    isActive: true,
  },
];

/**
 * Default CDN configuration
 */
export const cdnConfig: CDNConfig = {
  provider: process.env.CDN_PROVIDER === 'cloudfront' ? 'cloudfront' : 'cloudflare',
  regions: CDN_REGIONS,
  cachePolicy: {
    static: {
      ttl: 31536000, // 1 year
      maxAge: 31536000,
      staleWhileRevalidate: 86400, // 1 day
    },
    dynamic: {
      ttl: 3600, // 1 hour
      maxAge: 3600,
      staleIfError: 86400,
    },
    api: {
      ttl: 0, // No cache by default
      bypassPaths: ['/api/auth/*', '/api/payments/*', '/api/admin/*'],
    },
  },
  purgeStrategy: {
    auto: true,
    onDeploy: true,
    onContentUpdate: true,
    patterns: ['/*'],
  },
  routing: {
    strategy: 'latency',
    healthCheck: {
      enabled: true,
      interval: 30000, // 30s
      timeout: 5000, // 5s
      unhealthyThreshold: 3,
    },
    fallback: {
      enabled: true,
      region: 'us-east',
    },
  },
};

/**
 * Asset types and their cache configurations
 */
export const ASSET_CACHE_CONFIG = {
  images: {
    extensions: ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif', '.svg'],
    ttl: 31536000,
    maxAge: 31536000,
    compress: true,
  },
  fonts: {
    extensions: ['.woff', '.woff2', '.ttf', '.eot', '.otf'],
    ttl: 31536000,
    maxAge: 31536000,
    compress: false,
  },
  scripts: {
    extensions: ['.js', '.mjs'],
    ttl: 86400, // 1 day
    maxAge: 86400,
    compress: true,
  },
  styles: {
    extensions: ['.css'],
    ttl: 86400,
    maxAge: 86400,
    compress: true,
  },
  documents: {
    extensions: ['.pdf', '.doc', '.docx', '.xls', '.xlsx'],
    ttl: 3600, // 1 hour
    maxAge: 3600,
    compress: true,
  },
  videos: {
    extensions: ['.mp4', '.webm', '.mov'],
    ttl: 31536000,
    maxAge: 31536000,
    compress: false,
  },
};

/**
 * CloudFlare specific configuration
 */
export const CLOUDFLARE_CONFIG = {
  zoneId: process.env.CLOUDFLARE_ZONE_ID || '',
  apiToken: process.env.CLOUDFLARE_API_TOKEN || '',
  accountId: process.env.CLOUDFLARE_ACCOUNT_ID || '',
  apiUrl: 'https://api.cloudflare.com/client/v4',
  features: {
    argo: true, // Smart routing
    polish: true, // Image optimization
    mirage: true, // Lazy loading
    railgun: false,
    rocketLoader: false,
  },
};

/**
 * AWS CloudFront specific configuration
 */
export const CLOUDFRONT_CONFIG = {
  distributionId: process.env.CLOUDFRONT_DISTRIBUTION_ID || '',
  region: process.env.AWS_REGION || 'us-east-1',
  accessKeyId: process.env.AWS_ACCESS_KEY_ID || '',
  secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY || '',
  priceClass: 'PriceClass_All', // Use all edge locations
  viewerProtocolPolicy: 'redirect-to-https',
  allowedMethods: ['GET', 'HEAD', 'OPTIONS'],
  cachedMethods: ['GET', 'HEAD', 'OPTIONS'],
};

/**
 * Get CDN configuration based on environment
 */
export function getCDNConfig(): CDNConfig {
  return cdnConfig;
}

/**
 * Get region by country code
 */
export function getRegionByCountry(countryCode: string): CDNRegion | undefined {
  return CDN_REGIONS.find((region) =>
    region.countries.includes(countryCode.toUpperCase())
  );
}

/**
 * Get nearest region based on coordinates
 */
export function getNearestRegion(
  latitude: number,
  longitude: number
): CDNRegion {
  let nearestRegion = CDN_REGIONS[0];
  let minDistance = Number.MAX_VALUE;

  for (const region of CDN_REGIONS) {
    if (!region.isActive) continue;

    const distance = calculateDistance(
      latitude,
      longitude,
      region.latitude,
      region.longitude
    );

    if (distance < minDistance) {
      minDistance = distance;
      nearestRegion = region;
    }
  }

  return nearestRegion;
}

/**
 * Calculate distance between two coordinates (Haversine formula)
 */
function calculateDistance(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number
): number {
  const R = 6371; // Earth's radius in km
  const dLat = toRadians(lat2 - lat1);
  const dLon = toRadians(lon2 - lon1);

  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(toRadians(lat1)) *
      Math.cos(toRadians(lat2)) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);

  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
}

function toRadians(degrees: number): number {
  return degrees * (Math.PI / 180);
}
