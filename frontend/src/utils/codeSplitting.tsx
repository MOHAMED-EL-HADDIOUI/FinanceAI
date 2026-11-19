// Code Splitting Utilities - Route-based lazy loading with loading states

import React, { Suspense, lazy, ComponentType } from 'react';

interface LazyRouteOptions {
  fallback?: React.ReactNode;
  preload?: boolean;
  errorBoundary?: boolean;
}

interface PreloadableComponent<T = any> extends React.LazyExoticComponent<ComponentType<T>> {
  preload?: () => Promise<{ default: ComponentType<T> }>;
}

/**
 * Create lazy-loaded route component with preload support
 * 
 * @example
 * ```tsx
 * const Dashboard = lazyRoute(() => import('./pages/Dashboard'));
 * 
 * // Preload on hover
 * <Link to="/dashboard" onMouseEnter={() => Dashboard.preload()}>
 *   Dashboard
 * </Link>
 * ```
 */
export function lazyRoute<T = any>(
  importFunc: () => Promise<{ default: ComponentType<T> }>,
  options: LazyRouteOptions = {}
): PreloadableComponent<T> {
  const LazyComponent = lazy(importFunc) as PreloadableComponent<T>;
  
  // Add preload method
  LazyComponent.preload = importFunc;
  
  return LazyComponent;
}

/**
 * Wrapper for lazy route with suspense and error boundary
 */
export function LazyRoute({
  component: Component,
  fallback,
  errorBoundary = true,
  ...props
}: {
  component: PreloadableComponent;
  fallback?: React.ReactNode;
  errorBoundary?: boolean;
  [key: string]: any;
}) {
  const defaultFallback = (
    <div className="lazy-route-loading">
      <div className="lazy-route-spinner" />
      <p>Loading...</p>
    </div>
  );
  
  const content = (
    <Suspense fallback={fallback || defaultFallback}>
      <Component {...props} />
    </Suspense>
  );
  
  if (errorBoundary) {
    return <RouteErrorBoundary>{content}</RouteErrorBoundary>;
  }
  
  return content;
}

/**
 * Error boundary for route loading failures
 */
class RouteErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; error?: Error }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  
  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }
  
  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('[Route Error]:', error, errorInfo);
  }
  
  render() {
    if (this.state.hasError) {
      return (
        <div className="lazy-route-error">
          <h2>Failed to load page</h2>
          <p>{this.state.error?.message || 'Unknown error'}</p>
          <button onClick={() => window.location.reload()}>
            Reload Page
          </button>
        </div>
      );
    }
    
    return this.props.children;
  }
}

/**
 * Preload multiple routes
 */
export function preloadRoutes(components: PreloadableComponent[]): void {
  components.forEach(component => {
    if (component.preload) {
      component.preload();
    }
  });
}

/**
 * Route configuration with lazy loading
 */
export interface RouteConfig {
  path: string;
  component: PreloadableComponent;
  preload?: boolean;
  exact?: boolean;
}

/**
 * Create route configuration with automatic preloading
 */
export function createRoutes(configs: Omit<RouteConfig, 'component'>[]): RouteConfig[] {
  return configs.map(config => ({
    ...config,
    component: lazyRoute(() => import(`../pages/${config.path}`))
  }));
}

// Preload on link hover
export function useLinkPreload(component: PreloadableComponent) {
  return {
    onMouseEnter: () => {
      if (component.preload) {
        component.preload();
      }
    },
    onTouchStart: () => {
      if (component.preload) {
        component.preload();
      }
    }
  };
}

// Prefetch on viewport intersection
export function usePrefetchOnVisible(
  component: PreloadableComponent,
  ref: React.RefObject<HTMLElement>
) {
  React.useEffect(() => {
    const element = ref.current;
    if (!element || !component.preload) return;
    
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting && component.preload) {
            component.preload();
            observer.disconnect();
          }
        });
      },
      { rootMargin: '50px' }
    );
    
    observer.observe(element);
    
    return () => observer.disconnect();
  }, [component, ref]);
}
