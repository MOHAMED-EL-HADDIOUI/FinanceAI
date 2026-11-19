/**
 * GeoIP Utility for IP-based Region Detection
 * Phase 3 Week 1 Day 1
 */

import axios from 'axios';

export interface GeoIPResult {
  ip: string;
  country: string;
  countryCode: string;
  region: string;
  regionCode: string;
  city: string;
  latitude: number;
  longitude: number;
  timezone: string;
  isp: string;
  organization: string;
  isVPN: boolean;
  isProxy: boolean;
  isTor: boolean;
}

export class GeoIPService {
  private cache: Map<string, { data: GeoIPResult; expiresAt: number }> =
    new Map();
  private cacheTimeout = 3600000; // 1 hour

  /**
   * Lookup IP address location
   */
  async lookup(ip: string): Promise<GeoIPResult | null> {
    // Check cache first
    const cached = this.cache.get(ip);
    if (cached && cached.expiresAt > Date.now()) {
      return cached.data;
    }

    try {
      // Try primary provider (ip-api.com)
      const result = await this.lookupIPAPI(ip);
      if (result) {
        this.cacheResult(ip, result);
        return result;
      }

      // Fallback to ipinfo.io
      const fallback = await this.lookupIPInfo(ip);
      if (fallback) {
        this.cacheResult(ip, fallback);
        return fallback;
      }

      return null;
    } catch (error) {
      console.error('GeoIP lookup error:', error);
      return null;
    }
  }

  /**
   * Lookup using ip-api.com (free, 45 req/min)
   */
  private async lookupIPAPI(ip: string): Promise<GeoIPResult | null> {
    try {
      const response = await axios.get(
        `http://ip-api.com/json/${ip}?fields=status,message,country,countryCode,region,regionName,city,lat,lon,timezone,isp,org,proxy,hosting`
      );

      const data = response.data;

      if (data.status !== 'success') {
        return null;
      }

      return {
        ip,
        country: data.country,
        countryCode: data.countryCode,
        region: data.regionName,
        regionCode: data.region,
        city: data.city,
        latitude: data.lat,
        longitude: data.lon,
        timezone: data.timezone,
        isp: data.isp,
        organization: data.org,
        isVPN: data.proxy || false,
        isProxy: data.proxy || false,
        isTor: data.hosting || false,
      };
    } catch (error) {
      console.error('ip-api.com lookup error:', error);
      return null;
    }
  }

  /**
   * Lookup using ipinfo.io (fallback)
   */
  private async lookupIPInfo(ip: string): Promise<GeoIPResult | null> {
    const token = process.env.IPINFO_TOKEN;
    if (!token) {
      return null;
    }

    try {
      const response = await axios.get(`https://ipinfo.io/${ip}/json`, {
        params: { token },
      });

      const data = response.data;
      const [latitude, longitude] = data.loc.split(',').map(parseFloat);

      return {
        ip,
        country: data.country_name || data.country,
        countryCode: data.country,
        region: data.region,
        regionCode: data.region,
        city: data.city,
        latitude,
        longitude,
        timezone: data.timezone,
        isp: data.org,
        organization: data.org,
        isVPN: data.privacy?.vpn || false,
        isProxy: data.privacy?.proxy || false,
        isTor: data.privacy?.tor || false,
      };
    } catch (error) {
      console.error('ipinfo.io lookup error:', error);
      return null;
    }
  }

  /**
   * Detect if IP is from VPN/Proxy/Tor
   */
  async detectVPN(ip: string): Promise<boolean> {
    const result = await this.lookup(ip);
    return result?.isVPN || result?.isProxy || result?.isTor || false;
  }

  /**
   * Get ISP information
   */
  async getISP(ip: string): Promise<string | null> {
    const result = await this.lookup(ip);
    return result?.isp || null;
  }

  /**
   * Get timezone for IP
   */
  async getTimezone(ip: string): Promise<string | null> {
    const result = await this.lookup(ip);
    return result?.timezone || null;
  }

  /**
   * Batch lookup multiple IPs
   */
  async batchLookup(ips: string[]): Promise<Map<string, GeoIPResult | null>> {
    const results = new Map<string, GeoIPResult | null>();

    // Process in batches of 10 to respect rate limits
    const batchSize = 10;
    for (let i = 0; i < ips.length; i += batchSize) {
      const batch = ips.slice(i, i + batchSize);
      const promises = batch.map((ip) => this.lookup(ip));
      const batchResults = await Promise.all(promises);

      batch.forEach((ip, index) => {
        results.set(ip, batchResults[index]);
      });

      // Wait 1 second between batches to respect rate limits
      if (i + batchSize < ips.length) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
      }
    }

    return results;
  }

  /**
   * Cache result
   */
  private cacheResult(ip: string, result: GeoIPResult): void {
    this.cache.set(ip, {
      data: result,
      expiresAt: Date.now() + this.cacheTimeout,
    });
  }

  /**
   * Clear cache
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * Get cache size
   */
  getCacheSize(): number {
    return this.cache.size;
  }
}

export const geoipService = new GeoIPService();

/**
 * Extract IP from request headers
 */
export function extractIP(
  headers: Record<string, string | string[] | undefined>
): string {
  // Try various headers in order of preference
  const candidates = [
    headers['cf-connecting-ip'], // CloudFlare
    headers['x-real-ip'], // Nginx
    headers['x-forwarded-for'], // Standard proxy
    headers['x-client-ip'], // Apache
    headers['x-cluster-client-ip'], // Load balancer
  ];

  for (const candidate of candidates) {
    if (candidate) {
      const ip = Array.isArray(candidate)
        ? candidate[0]
        : candidate.split(',')[0].trim();
      if (isValidIP(ip)) {
        return ip;
      }
    }
  }

  return '';
}

/**
 * Validate IP address format
 */
export function isValidIP(ip: string): boolean {
  // IPv4 regex
  const ipv4Regex =
    /^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/;

  // IPv6 regex (simplified)
  const ipv6Regex =
    /^(([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}|::([0-9a-fA-F]{1,4}:){0,6}[0-9a-fA-F]{1,4})$/;

  return ipv4Regex.test(ip) || ipv6Regex.test(ip);
}

/**
 * Check if IP is private/internal
 */
export function isPrivateIP(ip: string): boolean {
  const parts = ip.split('.').map(Number);

  if (parts.length !== 4) {
    return false;
  }

  // 10.0.0.0/8
  if (parts[0] === 10) {
    return true;
  }

  // 172.16.0.0/12
  if (parts[0] === 172 && parts[1] >= 16 && parts[1] <= 31) {
    return true;
  }

  // 192.168.0.0/16
  if (parts[0] === 192 && parts[1] === 168) {
    return true;
  }

  // 127.0.0.0/8 (localhost)
  if (parts[0] === 127) {
    return true;
  }

  return false;
}
