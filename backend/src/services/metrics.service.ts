/**
 * Metrics Collection Service (Prometheus-Compatible)
 * Phase 3 Week 1 Day 5
 */

export interface Metric {
  name: string;
  type: 'counter' | 'gauge' | 'histogram' | 'summary';
  help: string;
  labels?: Record<string, string>;
  value: number;
  timestamp: Date;
}

export interface HistogramBucket {
  le: number; // Less than or equal
  count: number;
}

export interface HistogramMetric extends Metric {
  type: 'histogram';
  buckets: HistogramBucket[];
  sum: number;
  count: number;
}

export interface SummaryMetric extends Metric {
  type: 'summary';
  quantiles: Map<number, number>; // 0.5 -> value, 0.95 -> value, 0.99 -> value
  sum: number;
  count: number;
}

export class MetricsService {
  private counters: Map<string, number> = new Map();
  private gauges: Map<string, number> = new Map();
  private histograms: Map<string, HistogramMetric> = new Map();
  private summaries: Map<string, SummaryMetric> = new Map();

  private defaultHistogramBuckets = [
    0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10,
  ];

  /**
   * Increment counter
   */
  incrementCounter(name: string, labels?: Record<string, string>, value: number = 1): void {
    const key = this.getKey(name, labels);
    const current = this.counters.get(key) || 0;
    this.counters.set(key, current + value);
  }

  /**
   * Set gauge value
   */
  setGauge(name: string, labels: Record<string, string> | undefined, value: number): void {
    const key = this.getKey(name, labels);
    this.gauges.set(key, value);
  }

  /**
   * Increment gauge
   */
  incrementGauge(name: string, labels?: Record<string, string>, value: number = 1): void {
    const key = this.getKey(name, labels);
    const current = this.gauges.get(key) || 0;
    this.gauges.set(key, current + value);
  }

  /**
   * Decrement gauge
   */
  decrementGauge(name: string, labels?: Record<string, string>, value: number = 1): void {
    const key = this.getKey(name, labels);
    const current = this.gauges.get(key) || 0;
    this.gauges.set(key, current - value);
  }

  /**
   * Observe histogram value
   */
  observeHistogram(
    name: string,
    value: number,
    labels?: Record<string, string>,
    buckets?: number[]
  ): void {
    const key = this.getKey(name, labels);
    let histogram = this.histograms.get(key);

    if (!histogram) {
      const bucketArray = buckets || this.defaultHistogramBuckets;
      histogram = {
        name,
        type: 'histogram',
        help: `Histogram for ${name}`,
        labels,
        value: 0,
        timestamp: new Date(),
        buckets: bucketArray.map((le) => ({ le, count: 0 })),
        sum: 0,
        count: 0,
      };
      this.histograms.set(key, histogram);
    }

    // Update buckets
    for (const bucket of histogram.buckets) {
      if (value <= bucket.le) {
        bucket.count++;
      }
    }

    histogram.sum += value;
    histogram.count++;
    histogram.timestamp = new Date();
  }

  /**
   * Observe summary value
   */
  observeSummary(
    name: string,
    value: number,
    labels?: Record<string, string>
  ): void {
    const key = this.getKey(name, labels);
    let summary = this.summaries.get(key);

    if (!summary) {
      summary = {
        name,
        type: 'summary',
        help: `Summary for ${name}`,
        labels,
        value: 0,
        timestamp: new Date(),
        quantiles: new Map([
          [0.5, 0],
          [0.95, 0],
          [0.99, 0],
        ]),
        sum: 0,
        count: 0,
      };
      this.summaries.set(key, summary);
    }

    summary.sum += value;
    summary.count++;
    summary.timestamp = new Date();

    // Update quantiles (simplified, in production use proper algorithm)
    // For now, just update with current value
    summary.quantiles.set(0.5, value);
    summary.quantiles.set(0.95, value);
    summary.quantiles.set(0.99, value);
  }

  /**
   * Get counter value
   */
  getCounter(name: string, labels?: Record<string, string>): number {
    const key = this.getKey(name, labels);
    return this.counters.get(key) || 0;
  }

  /**
   * Get gauge value
   */
  getGauge(name: string, labels?: Record<string, string>): number {
    const key = this.getKey(name, labels);
    return this.gauges.get(key) || 0;
  }

  /**
   * Get histogram
   */
  getHistogram(name: string, labels?: Record<string, string>): HistogramMetric | undefined {
    const key = this.getKey(name, labels);
    return this.histograms.get(key);
  }

  /**
   * Get summary
   */
  getSummary(name: string, labels?: Record<string, string>): SummaryMetric | undefined {
    const key = this.getKey(name, labels);
    return this.summaries.get(key);
  }

  /**
   * Get all metrics
   */
  getAllMetrics(): {
    counters: Map<string, number>;
    gauges: Map<string, number>;
    histograms: Map<string, HistogramMetric>;
    summaries: Map<string, SummaryMetric>;
  } {
    return {
      counters: new Map(this.counters),
      gauges: new Map(this.gauges),
      histograms: new Map(this.histograms),
      summaries: new Map(this.summaries),
    };
  }

  /**
   * Export metrics in Prometheus format
   */
  exportPrometheus(): string {
    const lines: string[] = [];

    // Counters
    for (const [key, value] of this.counters) {
      const { name, labels } = this.parseKey(key);
      lines.push(`# TYPE ${name} counter`);
      lines.push(`${name}${this.formatLabels(labels)} ${value}`);
    }

    // Gauges
    for (const [key, value] of this.gauges) {
      const { name, labels } = this.parseKey(key);
      lines.push(`# TYPE ${name} gauge`);
      lines.push(`${name}${this.formatLabels(labels)} ${value}`);
    }

    // Histograms
    for (const [key, histogram] of this.histograms) {
      lines.push(`# TYPE ${histogram.name} histogram`);

      for (const bucket of histogram.buckets) {
        lines.push(
          `${histogram.name}_bucket${this.formatLabels({
            ...histogram.labels,
            le: bucket.le.toString(),
          })} ${bucket.count}`
        );
      }

      lines.push(
        `${histogram.name}_bucket${this.formatLabels({
          ...histogram.labels,
          le: '+Inf',
        })} ${histogram.count}`
      );

      lines.push(
        `${histogram.name}_sum${this.formatLabels(histogram.labels)} ${histogram.sum}`
      );
      lines.push(
        `${histogram.name}_count${this.formatLabels(histogram.labels)} ${histogram.count}`
      );
    }

    // Summaries
    for (const [key, summary] of this.summaries) {
      lines.push(`# TYPE ${summary.name} summary`);

      for (const [quantile, value] of summary.quantiles) {
        lines.push(
          `${summary.name}${this.formatLabels({
            ...summary.labels,
            quantile: quantile.toString(),
          })} ${value}`
        );
      }

      lines.push(
        `${summary.name}_sum${this.formatLabels(summary.labels)} ${summary.sum}`
      );
      lines.push(
        `${summary.name}_count${this.formatLabels(summary.labels)} ${summary.count}`
      );
    }

    return lines.join('\n');
  }

  /**
   * Reset all metrics
   */
  reset(): void {
    this.counters.clear();
    this.gauges.clear();
    this.histograms.clear();
    this.summaries.clear();
  }

  /**
   * Reset specific metric
   */
  resetMetric(name: string, labels?: Record<string, string>): void {
    const key = this.getKey(name, labels);
    this.counters.delete(key);
    this.gauges.delete(key);
    this.histograms.delete(key);
    this.summaries.delete(key);
  }

  /**
   * Generate key from name and labels
   */
  private getKey(name: string, labels?: Record<string, string>): string {
    if (!labels || Object.keys(labels).length === 0) {
      return name;
    }

    const labelPairs = Object.entries(labels)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([k, v]) => `${k}="${v}"`)
      .join(',');

    return `${name}{${labelPairs}}`;
  }

  /**
   * Parse key back to name and labels
   */
  private parseKey(key: string): { name: string; labels?: Record<string, string> } {
    const match = key.match(/^([^{]+)(?:\{([^}]+)\})?$/);
    if (!match) {
      return { name: key };
    }

    const name = match[1];
    const labelsStr = match[2];

    if (!labelsStr) {
      return { name };
    }

    const labels: Record<string, string> = {};
    for (const pair of labelsStr.split(',')) {
      const [k, v] = pair.split('=');
      labels[k] = v.replace(/"/g, '');
    }

    return { name, labels };
  }

  /**
   * Format labels for Prometheus export
   */
  private formatLabels(labels?: Record<string, string>): string {
    if (!labels || Object.keys(labels).length === 0) {
      return '';
    }

    const pairs = Object.entries(labels)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([k, v]) => `${k}="${v}"`)
      .join(',');

    return `{${pairs}}`;
  }

  /**
   * Record HTTP request
   */
  recordHTTPRequest(
    method: string,
    path: string,
    statusCode: number,
    durationMs: number
  ): void {
    // Counter: total requests
    this.incrementCounter('http_requests_total', {
      method,
      path,
      status: statusCode.toString(),
    });

    // Histogram: request duration
    this.observeHistogram('http_request_duration_ms', durationMs, {
      method,
      path,
    });

    // Counter: status codes
    this.incrementCounter('http_response_status', {
      status: statusCode.toString(),
    });
  }

  /**
   * Record cache operation
   */
  recordCacheOperation(
    tier: 'memory' | 'redis' | 'edge',
    operation: 'get' | 'set' | 'delete',
    hit: boolean,
    durationMs: number
  ): void {
    // Counter: operations
    this.incrementCounter('cache_operations_total', { tier, operation });

    // Counter: hits/misses
    if (operation === 'get') {
      this.incrementCounter('cache_hits_total', { tier, hit: hit.toString() });
    }

    // Histogram: operation duration
    this.observeHistogram('cache_operation_duration_ms', durationMs, {
      tier,
      operation,
    });
  }

  /**
   * Record database query
   */
  recordDatabaseQuery(
    table: string,
    operation: 'select' | 'insert' | 'update' | 'delete',
    durationMs: number,
    rowCount: number
  ): void {
    // Counter: queries
    this.incrementCounter('db_queries_total', { table, operation });

    // Histogram: query duration
    this.observeHistogram('db_query_duration_ms', durationMs, {
      table,
      operation,
    });

    // Gauge: rows affected
    this.setGauge('db_rows_affected', { table, operation }, rowCount);
  }

  /**
   * Get statistics
   */
  getStats(): {
    totalCounters: number;
    totalGauges: number;
    totalHistograms: number;
    totalSummaries: number;
  } {
    return {
      totalCounters: this.counters.size,
      totalGauges: this.gauges.size,
      totalHistograms: this.histograms.size,
      totalSummaries: this.summaries.size,
    };
  }
}

export const metricsService = new MetricsService();
