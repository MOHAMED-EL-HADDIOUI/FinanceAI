/**
 * Edge Cache Service for Multi-Tier Caching Strategy
 * Phase 3 Week 1 Day 4
 */

import { createClient, RedisClientType } from 'redis';

export interface CacheEntry<T = any> {
  key: string;
  value: T;
  ttl: number;
  createdAt: Date;
  expiresAt: Date;
  region: string;
  hits: number;
  size: number; // bytes
}

export interface CacheStats {
  tier: 'memory' | 'redis' | 'edge';
  totalKeys: number;
  totalSize: number; // bytes
  hits: number;
  misses: number;
  hitRate: number; // 0-1
  evictions: number;
  avgLatency: number; // ms
}

export interface CacheConfig {
  memory: {
    maxSize: number; // bytes
    maxKeys: number;
    ttl: number; // seconds
  };
  redis: {
    enabled: boolean;
    url?: string;
    ttl: number;
  };
  edge: {
    enabled: boolean;
    regions: string[];
    ttl: number;
  };
}

export class EdgeCacheService {
  // Tier 1: In-memory cache (fastest, smallest)
  private memoryCache: Map<string, CacheEntry> = new Map();
  private memoryCacheSize = 0;
  private memoryStats = { hits: 0, misses: 0, evictions: 0, latencies: [] as number[] };

  // Tier 2: Redis cache (fast, medium)
  private redisClient: RedisClientType | null = null;
  private redisStats = { hits: 0, misses: 0, latencies: [] as number[] };

  // Tier 3: Edge cache (CDN, largest)
  private edgeStats = { hits: 0, misses: 0, latencies: [] as number[] };

  private config: CacheConfig = {
    memory: {
      maxSize: 100 * 1024 * 1024, // 100MB
      maxKeys: 10000,
      ttl: 300, // 5 minutes
    },
    redis: {
      enabled: !!process.env.REDIS_URL,
      url: process.env.REDIS_URL,
      ttl: 3600, // 1 hour
    },
    edge: {
      enabled: true,
      regions: ['us-east', 'eu-west', 'asia-southeast'],
      ttl: 86400, // 24 hours
    },
  };

  constructor(config?: Partial<CacheConfig>) {
    if (config) {
      this.config = { ...this.config, ...config };
    }

    this.initializeRedis();
  }

  /**
   * Initialize Redis connection
   */
  private async initializeRedis(): Promise<void> {
    if (!this.config.redis.enabled || !this.config.redis.url) {
      return;
    }

    try {
      this.redisClient = createClient({ url: this.config.redis.url });

      this.redisClient.on('error', (err) => {
        console.error('Redis error:', err);
      });

      await this.redisClient.connect();
      console.log('Redis cache connected');
    } catch (error) {
      console.error('Failed to connect to Redis:', error);
      this.redisClient = null;
    }
  }

  /**
   * Get value from cache (checks all tiers)
   */
  async get<T = any>(key: string, region?: string): Promise<T | null> {
    const startTime = Date.now();

    // Tier 1: Memory cache
    const memoryResult = this.getFromMemory<T>(key);
    if (memoryResult !== null) {
      this.recordLatency('memory', Date.now() - startTime);
      this.memoryStats.hits++;
      return memoryResult;
    }
    this.memoryStats.misses++;

    // Tier 2: Redis cache
    if (this.redisClient) {
      const redisResult = await this.getFromRedis<T>(key);
      if (redisResult !== null) {
        this.recordLatency('redis', Date.now() - startTime);
        this.redisStats.hits++;

        // Promote to memory cache
        await this.setInMemory(key, redisResult, this.config.memory.ttl, region);

        return redisResult;
      }
      this.redisStats.misses++;
    }

    // Tier 3: Edge cache (CDN)
    if (this.config.edge.enabled && region) {
      const edgeResult = await this.getFromEdge<T>(key, region);
      if (edgeResult !== null) {
        this.recordLatency('edge', Date.now() - startTime);
        this.edgeStats.hits++;

        // Promote to Redis and memory
        if (this.redisClient) {
          await this.setInRedis(key, edgeResult, this.config.redis.ttl);
        }
        await this.setInMemory(key, edgeResult, this.config.memory.ttl, region);

        return edgeResult;
      }
      this.edgeStats.misses++;
    }

    return null;
  }

  /**
   * Set value in cache (writes to all tiers)
   */
  async set<T = any>(
    key: string,
    value: T,
    ttl?: number,
    region?: string
  ): Promise<void> {
    // Tier 1: Memory
    await this.setInMemory(key, value, ttl || this.config.memory.ttl, region);

    // Tier 2: Redis
    if (this.redisClient) {
      await this.setInRedis(key, value, ttl || this.config.redis.ttl);
    }

    // Tier 3: Edge (CDN) - in production, would push to CDN
    if (this.config.edge.enabled && region) {
      await this.setInEdge(key, value, ttl || this.config.edge.ttl, region);
    }
  }

  /**
   * Delete value from all cache tiers
   */
  async delete(key: string, region?: string): Promise<void> {
    // Memory
    const entry = this.memoryCache.get(key);
    if (entry) {
      this.memoryCacheSize -= entry.size;
      this.memoryCache.delete(key);
    }

    // Redis
    if (this.redisClient) {
      await this.redisClient.del(key);
    }

    // Edge
    if (this.config.edge.enabled && region) {
      await this.deleteFromEdge(key, region);
    }
  }

  /**
   * Clear all caches
   */
  async clear(): Promise<void> {
    // Memory
    this.memoryCache.clear();
    this.memoryCacheSize = 0;

    // Redis
    if (this.redisClient) {
      await this.redisClient.flushDb();
    }

    // Edge - in production, would issue CDN purge
    console.log('Edge cache clear requested');
  }

  /**
   * Get from memory cache
   */
  private getFromMemory<T>(key: string): T | null {
    const entry = this.memoryCache.get(key);
    if (!entry) return null;

    // Check expiration
    if (Date.now() >= entry.expiresAt.getTime()) {
      this.memoryCache.delete(key);
      this.memoryCacheSize -= entry.size;
      return null;
    }

    // Increment hits
    entry.hits++;

    return entry.value as T;
  }

  /**
   * Set in memory cache
   */
  private async setInMemory<T>(
    key: string,
    value: T,
    ttl: number,
    region?: string
  ): Promise<void> {
    const serialized = JSON.stringify(value);
    const size = Buffer.byteLength(serialized, 'utf8');

    // Check size limits
    if (size > this.config.memory.maxSize) {
      console.warn(`Value too large for memory cache: ${size} bytes`);
      return;
    }

    // Evict if necessary
    while (
      (this.memoryCacheSize + size > this.config.memory.maxSize ||
        this.memoryCache.size >= this.config.memory.maxKeys) &&
      this.memoryCache.size > 0
    ) {
      this.evictFromMemory();
    }

    const entry: CacheEntry<T> = {
      key,
      value,
      ttl,
      createdAt: new Date(),
      expiresAt: new Date(Date.now() + ttl * 1000),
      region: region || 'unknown',
      hits: 0,
      size,
    };

    this.memoryCache.set(key, entry);
    this.memoryCacheSize += size;
  }

  /**
   * Evict least recently used entry from memory
   */
  private evictFromMemory(): void {
    let oldestEntry: CacheEntry | null = null;
    let oldestKey: string | null = null;

    for (const [key, entry] of this.memoryCache) {
      if (!oldestEntry || entry.createdAt < oldestEntry.createdAt) {
        oldestEntry = entry;
        oldestKey = key;
      }
    }

    if (oldestKey && oldestEntry) {
      this.memoryCache.delete(oldestKey);
      this.memoryCacheSize -= oldestEntry.size;
      this.memoryStats.evictions++;
    }
  }

  /**
   * Get from Redis cache
   */
  private async getFromRedis<T>(key: string): Promise<T | null> {
    if (!this.redisClient) return null;

    try {
      const value = await this.redisClient.get(key);
      if (!value) return null;

      return JSON.parse(value) as T;
    } catch (error) {
      console.error('Redis get error:', error);
      return null;
    }
  }

  /**
   * Set in Redis cache
   */
  private async setInRedis<T>(key: string, value: T, ttl: number): Promise<void> {
    if (!this.redisClient) return;

    try {
      const serialized = JSON.stringify(value);
      await this.redisClient.setEx(key, ttl, serialized);
    } catch (error) {
      console.error('Redis set error:', error);
    }
  }

  /**
   * Get from edge cache (CDN)
   */
  private async getFromEdge<T>(key: string, region: string): Promise<T | null> {
    // In production, would fetch from CDN edge location
    // For now, simulate with local storage
    console.log(`Would fetch from edge cache: ${region}/${key}`);
    return null;
  }

  /**
   * Set in edge cache (CDN)
   */
  private async setInEdge<T>(
    key: string,
    value: T,
    ttl: number,
    region: string
  ): Promise<void> {
    // In production, would push to CDN edge location
    console.log(`Would push to edge cache: ${region}/${key}, TTL: ${ttl}s`);
  }

  /**
   * Delete from edge cache
   */
  private async deleteFromEdge(key: string, region: string): Promise<void> {
    // In production, would issue CDN purge
    console.log(`Would purge from edge cache: ${region}/${key}`);
  }

  /**
   * Record latency for tier
   */
  private recordLatency(tier: 'memory' | 'redis' | 'edge', latency: number): void {
    const stats =
      tier === 'memory'
        ? this.memoryStats
        : tier === 'redis'
        ? this.redisStats
        : this.edgeStats;

    stats.latencies.push(latency);

    // Keep only last 1000 latencies
    if (stats.latencies.length > 1000) {
      stats.latencies = stats.latencies.slice(-1000);
    }
  }

  /**
   * Get cache statistics
   */
  getStats(): {
    memory: CacheStats;
    redis: CacheStats;
    edge: CacheStats;
    overall: {
      totalHits: number;
      totalMisses: number;
      overallHitRate: number;
    };
  } {
    const memoryStats: CacheStats = {
      tier: 'memory',
      totalKeys: this.memoryCache.size,
      totalSize: this.memoryCacheSize,
      hits: this.memoryStats.hits,
      misses: this.memoryStats.misses,
      hitRate:
        this.memoryStats.hits / (this.memoryStats.hits + this.memoryStats.misses) ||
        0,
      evictions: this.memoryStats.evictions,
      avgLatency:
        this.memoryStats.latencies.reduce((a, b) => a + b, 0) /
          this.memoryStats.latencies.length || 0,
    };

    const redisStats: CacheStats = {
      tier: 'redis',
      totalKeys: 0, // Would query Redis
      totalSize: 0,
      hits: this.redisStats.hits,
      misses: this.redisStats.misses,
      hitRate:
        this.redisStats.hits / (this.redisStats.hits + this.redisStats.misses) || 0,
      evictions: 0,
      avgLatency:
        this.redisStats.latencies.reduce((a, b) => a + b, 0) /
          this.redisStats.latencies.length || 0,
    };

    const edgeStats: CacheStats = {
      tier: 'edge',
      totalKeys: 0,
      totalSize: 0,
      hits: this.edgeStats.hits,
      misses: this.edgeStats.misses,
      hitRate:
        this.edgeStats.hits / (this.edgeStats.hits + this.edgeStats.misses) || 0,
      evictions: 0,
      avgLatency:
        this.edgeStats.latencies.reduce((a, b) => a + b, 0) /
          this.edgeStats.latencies.length || 0,
    };

    const totalHits =
      this.memoryStats.hits + this.redisStats.hits + this.edgeStats.hits;
    const totalMisses =
      this.memoryStats.misses + this.redisStats.misses + this.edgeStats.misses;

    return {
      memory: memoryStats,
      redis: redisStats,
      edge: edgeStats,
      overall: {
        totalHits,
        totalMisses,
        overallHitRate: totalHits / (totalHits + totalMisses) || 0,
      },
    };
  }

  /**
   * Reset statistics
   */
  resetStats(): void {
    this.memoryStats = { hits: 0, misses: 0, evictions: 0, latencies: [] };
    this.redisStats = { hits: 0, misses: 0, latencies: [] };
    this.edgeStats = { hits: 0, misses: 0, latencies: [] };
  }

  /**
   * Get cache keys
   */
  getKeys(pattern?: string): string[] {
    const keys = Array.from(this.memoryCache.keys());
    if (!pattern) return keys;

    const regex = new RegExp(pattern.replace(/\*/g, '.*'));
    return keys.filter((key) => regex.test(key));
  }

  /**
   * Check if key exists
   */
  async has(key: string): Promise<boolean> {
    // Check memory
    if (this.memoryCache.has(key)) {
      const entry = this.memoryCache.get(key)!;
      if (Date.now() < entry.expiresAt.getTime()) {
        return true;
      }
    }

    // Check Redis
    if (this.redisClient) {
      const exists = await this.redisClient.exists(key);
      return exists === 1;
    }

    return false;
  }

  /**
   * Get time to live for key
   */
  async ttl(key: string): Promise<number> {
    // Check memory first
    const entry = this.memoryCache.get(key);
    if (entry) {
      const remaining = entry.expiresAt.getTime() - Date.now();
      return Math.max(0, Math.floor(remaining / 1000));
    }

    // Check Redis
    if (this.redisClient) {
      return await this.redisClient.ttl(key);
    }

    return -1;
  }

  /**
   * Close connections
   */
  async close(): Promise<void> {
    if (this.redisClient) {
      await this.redisClient.quit();
      this.redisClient = null;
    }
  }
}

export const edgeCacheService = new EdgeCacheService();
