/**
 * useMediaQuery Hook
 * Phase 2B Week 6 - Day 1
 * 
 * Responsive hook for detecting media query breakpoints
 */

import { useState, useEffect, useMemo } from 'react';

/**
 * Predefined breakpoints
 */
export const BREAKPOINTS = {
  xs: 320,
  sm: 375,
  md: 768,
  lg: 1024,
  xl: 1440,
  xxl: 1920,
} as const;

/**
 * Media query hook
 * 
 * @param query - CSS media query string
 * @returns boolean - true if media query matches
 * 
 * @example
 * const isMobile = useMediaQuery('(max-width: 767px)');
 * const isTablet = useMediaQuery('(min-width: 768px) and (max-width: 1023px)');
 * const isDarkMode = useMediaQuery('(prefers-color-scheme: dark)');
 */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState<boolean>(() => {
    // Server-side rendering safe check
    if (typeof window === 'undefined') {
      return false;
    }
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    // Server-side rendering guard
    if (typeof window === 'undefined') {
      return;
    }

    const mediaQueryList = window.matchMedia(query);

    // Update state when media query changes
    const handleChange = (event: MediaQueryListEvent) => {
      setMatches(event.matches);
    };

    // Initial check
    setMatches(mediaQueryList.matches);

    // Modern browsers: addEventListener
    if (mediaQueryList.addEventListener) {
      mediaQueryList.addEventListener('change', handleChange);
      return () => mediaQueryList.removeEventListener('change', handleChange);
    } 
    // Legacy browsers: addListener
    else {
      mediaQueryList.addListener(handleChange);
      return () => mediaQueryList.removeListener(handleChange);
    }
  }, [query]);

  return matches;
}

/**
 * Predefined breakpoint hooks
 */

export function useIsMobile(): boolean {
  return useMediaQuery(`(max-width: ${BREAKPOINTS.md - 1}px)`);
}

export function useIsTablet(): boolean {
  return useMediaQuery(`(min-width: ${BREAKPOINTS.md}px) and (max-width: ${BREAKPOINTS.lg - 1}px)`);
}

export function useIsDesktop(): boolean {
  return useMediaQuery(`(min-width: ${BREAKPOINTS.lg}px)`);
}

export function useIsLargeDesktop(): boolean {
  return useMediaQuery(`(min-width: ${BREAKPOINTS.xl}px)`);
}

/**
 * Orientation hooks
 */

export function useIsPortrait(): boolean {
  return useMediaQuery('(orientation: portrait)');
}

export function useIsLandscape(): boolean {
  return useMediaQuery('(orientation: landscape)');
}

/**
 * Color scheme hooks
 */

export function usePrefersDarkMode(): boolean {
  return useMediaQuery('(prefers-color-scheme: dark)');
}

export function usePrefersLightMode(): boolean {
  return useMediaQuery('(prefers-color-scheme: light)');
}

/**
 * Accessibility hooks
 */

export function usePrefersReducedMotion(): boolean {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}

export function usePrefersHighContrast(): boolean {
  return useMediaQuery('(prefers-contrast: high)');
}

/**
 * Device capability hooks
 */

export function useIsRetina(): boolean {
  return useMediaQuery('(-webkit-min-device-pixel-ratio: 2), (min-resolution: 192dpi)');
}

export function useSupportsHover(): boolean {
  return useMediaQuery('(hover: hover) and (pointer: fine)');
}

export function useSupportsTouchOnly(): boolean {
  return useMediaQuery('(hover: none) and (pointer: coarse)');
}

/**
 * Composite breakpoint hook
 * Returns current breakpoint name
 * 
 * @returns 'mobile' | 'tablet' | 'desktop' | 'large-desktop'
 */
export function useBreakpoint(): 'mobile' | 'tablet' | 'desktop' | 'large-desktop' {
  const isMobile = useIsMobile();
  const isTablet = useIsTablet();
  const isLargeDesktop = useIsLargeDesktop();

  return useMemo(() => {
    if (isMobile) return 'mobile';
    if (isTablet) return 'tablet';
    if (isLargeDesktop) return 'large-desktop';
    return 'desktop';
  }, [isMobile, isTablet, isLargeDesktop]);
}

/**
 * Multiple breakpoint hook
 * Returns all matching breakpoints
 * 
 * @returns object with boolean flags for each breakpoint
 */
export function useBreakpoints() {
  const isMobile = useIsMobile();
  const isTablet = useIsTablet();
  const isDesktop = useIsDesktop();
  const isLargeDesktop = useIsLargeDesktop();
  const isPortrait = useIsPortrait();
  const isLandscape = useIsLandscape();

  return useMemo(
    () => ({
      isMobile,
      isTablet,
      isDesktop,
      isLargeDesktop,
      isPortrait,
      isLandscape,
      // Convenience flags
      isTouch: isMobile || isTablet,
      isLargeScreen: isDesktop || isLargeDesktop,
    }),
    [isMobile, isTablet, isDesktop, isLargeDesktop, isPortrait, isLandscape]
  );
}

export default useMediaQuery;
