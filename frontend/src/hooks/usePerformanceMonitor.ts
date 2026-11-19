import { useEffect, useState, useCallback } from 'react';

interface PerformanceMetrics {
  // Core Web Vitals
  fcp: number | null;      // First Contentful Paint
  lcp: number | null;      // Largest Contentful Paint
  fid: number | null;      // First Input Delay
  cls: number | null;      // Cumulative Layout Shift
  ttfb: number | null;     // Time to First Byte
  
  // Additional metrics
  domContentLoaded: number | null;
  loadComplete: number | null;
  memoryUsage: number | null;
  
  // Resource counts
  jsCount: number;
  cssCount: number;
  imageCount: number;
  fontCount: number;
}

interface PerformanceThresholds {
  fcp: { good: number; needsImprovement: number };
  lcp: { good: number; needsImprovement: number };
  fid: { good: number; needsImprovement: number };
  cls: { good: number; needsImprovement: number };
  ttfb: { good: number; needsImprovement: number };
}

const DEFAULT_THRESHOLDS: PerformanceThresholds = {
  fcp: { good: 1800, needsImprovement: 3000 },
  lcp: { good: 2500, needsImprovement: 4000 },
  fid: { good: 100, needsImprovement: 300 },
  cls: { good: 0.1, needsImprovement: 0.25 },
  ttfb: { good: 800, needsImprovement: 1800 }
};

export function usePerformanceMonitor(thresholds: PerformanceThresholds = DEFAULT_THRESHOLDS) {
  const [metrics, setMetrics] = useState<PerformanceMetrics>({
    fcp: null,
    lcp: null,
    fid: null,
    cls: null,
    ttfb: null,
    domContentLoaded: null,
    loadComplete: null,
    memoryUsage: null,
    jsCount: 0,
    cssCount: 0,
    imageCount: 0,
    fontCount: 0
  });
  
  // Measure FCP (First Contentful Paint)
  const measureFCP = useCallback(() => {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          const fcpEntry = entries.find(entry => entry.name === 'first-contentful-paint');
          
          if (fcpEntry) {
            setMetrics(prev => ({ ...prev, fcp: fcpEntry.startTime }));
            observer.disconnect();
          }
        });
        
        observer.observe({ entryTypes: ['paint'] });
      } catch (error) {
        console.error('[Performance] FCP measurement failed:', error);
      }
    }
  }, []);
  
  // Measure LCP (Largest Contentful Paint)
  const measureLCP = useCallback(() => {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          const lastEntry = entries[entries.length - 1] as any;
          
          if (lastEntry) {
            setMetrics(prev => ({ ...prev, lcp: lastEntry.renderTime || lastEntry.loadTime }));
          }
        });
        
        observer.observe({ entryTypes: ['largest-contentful-paint'] });
        
        // Disconnect on page hide
        document.addEventListener('visibilitychange', () => {
          if (document.visibilityState === 'hidden') {
            observer.disconnect();
          }
        }, { once: true });
      } catch (error) {
        console.error('[Performance] LCP measurement failed:', error);
      }
    }
  }, []);
  
  // Measure FID (First Input Delay)
  const measureFID = useCallback(() => {
    if ('PerformanceObserver' in window) {
      try {
        const observer = new PerformanceObserver((list) => {
          const entries = list.getEntries();
          const firstInput = entries[0] as any;
          
          if (firstInput) {
            setMetrics(prev => ({ ...prev, fid: firstInput.processingStart - firstInput.startTime }));
            observer.disconnect();
          }
        });
        
        observer.observe({ entryTypes: ['first-input'] });
      } catch (error) {
        console.error('[Performance] FID measurement failed:', error);
      }
    }
  }, []);
  
  // Measure CLS (Cumulative Layout Shift)
  const measureCLS = useCallback(() => {
    if ('PerformanceObserver' in window) {
      try {
        let clsScore = 0;
        
        const observer = new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if (!(entry as any).hadRecentInput) {
              clsScore += (entry as any).value;
              setMetrics(prev => ({ ...prev, cls: clsScore }));
            }
          }
        });
        
        observer.observe({ entryTypes: ['layout-shift'] });
      } catch (error) {
        console.error('[Performance] CLS measurement failed:', error);
      }
    }
  }, []);
  
  // Measure TTFB (Time to First Byte)
  const measureTTFB = useCallback(() => {
    if ('performance' in window && performance.timing) {
      const navigationEntry = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
      
      if (navigationEntry) {
        const ttfb = navigationEntry.responseStart - navigationEntry.requestStart;
        setMetrics(prev => ({ ...prev, ttfb }));
      }
    }
  }, []);
  
  // Measure navigation timing
  const measureNavigationTiming = useCallback(() => {
    if ('performance' in window) {
      const navigationEntry = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
      
      if (navigationEntry) {
        setMetrics(prev => ({
          ...prev,
          domContentLoaded: navigationEntry.domContentLoadedEventEnd - navigationEntry.fetchStart,
          loadComplete: navigationEntry.loadEventEnd - navigationEntry.fetchStart
        }));
      }
    }
  }, []);
  
  // Measure memory usage
  const measureMemoryUsage = useCallback(() => {
    if ('memory' in performance && (performance as any).memory) {
      const memory = (performance as any).memory;
      const usagePercent = (memory.usedJSHeapSize / memory.jsHeapSizeLimit) * 100;
      setMetrics(prev => ({ ...prev, memoryUsage: usagePercent }));
    }
  }, []);
  
  // Count resources
  const countResources = useCallback(() => {
    const resources = performance.getEntriesByType('resource') as PerformanceResourceTiming[];
    
    const counts = {
      jsCount: 0,
      cssCount: 0,
      imageCount: 0,
      fontCount: 0
    };
    
    resources.forEach(resource => {
      if (resource.name.endsWith('.js')) counts.jsCount++;
      else if (resource.name.endsWith('.css')) counts.cssCount++;
      else if (resource.name.match(/\.(jpg|jpeg|png|gif|webp|svg)$/i)) counts.imageCount++;
      else if (resource.name.match(/\.(woff|woff2|ttf|otf)$/i)) counts.fontCount++;
    });
    
    setMetrics(prev => ({ ...prev, ...counts }));
  }, []);
  
  // Initialize measurements
  useEffect(() => {
    measureFCP();
    measureLCP();
    measureFID();
    measureCLS();
    measureTTFB();
    
    // Wait for page load
    if (document.readyState === 'complete') {
      measureNavigationTiming();
      measureMemoryUsage();
      countResources();
    } else {
      window.addEventListener('load', () => {
        measureNavigationTiming();
        measureMemoryUsage();
        countResources();
      });
    }
  }, []);
  
  // Get metric rating
  const getRating = useCallback((
    metric: keyof PerformanceThresholds,
    value: number | null
  ): 'good' | 'needs-improvement' | 'poor' | 'unknown' => {
    if (value === null) return 'unknown';
    
    const threshold = thresholds[metric];
    if (value <= threshold.good) return 'good';
    if (value <= threshold.needsImprovement) return 'needs-improvement';
    return 'poor';
  }, [thresholds]);
  
  // Get all ratings
  const ratings = {
    fcp: getRating('fcp', metrics.fcp),
    lcp: getRating('lcp', metrics.lcp),
    fid: getRating('fid', metrics.fid),
    cls: getRating('cls', metrics.cls),
    ttfb: getRating('ttfb', metrics.ttfb)
  };
  
  // Get overall score (0-100)
  const getOverallScore = useCallback((): number => {
    const scores = Object.values(ratings).map(rating => {
      if (rating === 'good') return 100;
      if (rating === 'needs-improvement') return 50;
      if (rating === 'poor') return 0;
      return 50; // unknown
    });
    
    return Math.round(scores.reduce((a, b) => a + b, 0) / scores.length);
  }, [ratings]);
  
  return {
    metrics,
    ratings,
    overallScore: getOverallScore(),
    thresholds
  };
}

// Report performance to analytics
export function reportPerformanceMetrics(metrics: PerformanceMetrics): void {
  // Send to analytics endpoint
  if (navigator.sendBeacon) {
    navigator.sendBeacon('/api/analytics/performance', JSON.stringify(metrics));
  } else {
    fetch('/api/analytics/performance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(metrics),
      keepalive: true
    }).catch(console.error);
  }
}
