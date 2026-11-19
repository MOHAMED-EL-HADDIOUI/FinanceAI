/**
 * useViewport Hook
 * Phase 2B Week 6 - Day 1
 * 
 * Track viewport dimensions and scroll position
 */

import { useState, useEffect, useCallback, useMemo } from 'react';

interface ViewportDimensions {
  width: number;
  height: number;
}

interface ScrollPosition {
  x: number;
  y: number;
}

interface ViewportState {
  width: number;
  height: number;
  scrollX: number;
  scrollY: number;
  scrollDirection: 'up' | 'down' | 'none';
  isScrolling: boolean;
  isScrolledToTop: boolean;
  isScrolledToBottom: boolean;
}

/**
 * Get current viewport dimensions
 */
function getViewportDimensions(): ViewportDimensions {
  if (typeof window === 'undefined') {
    return { width: 0, height: 0 };
  }

  return {
    width: window.innerWidth,
    height: window.innerHeight,
  };
}

/**
 * Get current scroll position
 */
function getScrollPosition(): ScrollPosition {
  if (typeof window === 'undefined') {
    return { x: 0, y: 0 };
  }

  return {
    x: window.scrollX || window.pageXOffset,
    y: window.scrollY || window.pageYOffset,
  };
}

/**
 * Check if scrolled to bottom
 */
function isScrolledToBottom(): boolean {
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return false;
  }

  const scrollTop = window.scrollY;
  const scrollHeight = document.documentElement.scrollHeight;
  const clientHeight = window.innerHeight;

  return scrollTop + clientHeight >= scrollHeight - 10; // 10px threshold
}

/**
 * useViewport Hook
 * 
 * @returns ViewportState object with dimensions and scroll info
 * 
 * @example
 * const { width, height, scrollY, isScrolling } = useViewport();
 */
export function useViewport(): ViewportState {
  const [dimensions, setDimensions] = useState<ViewportDimensions>(getViewportDimensions);
  const [scroll, setScroll] = useState<ScrollPosition>(getScrollPosition);
  const [scrollDirection, setScrollDirection] = useState<'up' | 'down' | 'none'>('none');
  const [isScrolling, setIsScrolling] = useState(false);
  const [prevScrollY, setPrevScrollY] = useState(0);

  // Handle resize
  useEffect(() => {
    if (typeof window === 'undefined') return;

    let resizeTimeout: NodeJS.Timeout;

    const handleResize = () => {
      // Debounce resize events
      clearTimeout(resizeTimeout);
      resizeTimeout = setTimeout(() => {
        setDimensions(getViewportDimensions());
      }, 150);
    };

    window.addEventListener('resize', handleResize, { passive: true });
    
    return () => {
      window.removeEventListener('resize', handleResize);
      clearTimeout(resizeTimeout);
    };
  }, []);

  // Handle scroll
  useEffect(() => {
    if (typeof window === 'undefined') return;

    let scrollTimeout: NodeJS.Timeout;
    let rafId: number;

    const handleScroll = () => {
      // Use requestAnimationFrame for smooth updates
      rafId = requestAnimationFrame(() => {
        const newScroll = getScrollPosition();
        setScroll(newScroll);

        // Determine scroll direction
        if (newScroll.y > prevScrollY) {
          setScrollDirection('down');
        } else if (newScroll.y < prevScrollY) {
          setScrollDirection('up');
        }
        setPrevScrollY(newScroll.y);

        // Set scrolling state
        setIsScrolling(true);

        // Clear previous timeout
        clearTimeout(scrollTimeout);

        // Reset scrolling state after 150ms of no scroll
        scrollTimeout = setTimeout(() => {
          setIsScrolling(false);
        }, 150);
      });
    };

    window.addEventListener('scroll', handleScroll, { passive: true });

    return () => {
      window.removeEventListener('scroll', handleScroll);
      clearTimeout(scrollTimeout);
      cancelAnimationFrame(rafId);
    };
  }, [prevScrollY]);

  // Computed values
  const isScrolledToTop = scroll.y <= 10; // 10px threshold
  const isAtBottom = isScrolledToBottom();

  return useMemo(
    () => ({
      width: dimensions.width,
      height: dimensions.height,
      scrollX: scroll.x,
      scrollY: scroll.y,
      scrollDirection,
      isScrolling,
      isScrolledToTop,
      isScrolledToBottom: isAtBottom,
    }),
    [dimensions, scroll, scrollDirection, isScrolling, isScrolledToTop, isAtBottom]
  );
}

/**
 * useScrollPosition Hook
 * Simplified hook that only tracks scroll position
 * 
 * @returns ScrollPosition object
 */
export function useScrollPosition(): ScrollPosition {
  const [scroll, setScroll] = useState<ScrollPosition>(getScrollPosition);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    let rafId: number;

    const handleScroll = () => {
      rafId = requestAnimationFrame(() => {
        setScroll(getScrollPosition());
      });
    };

    window.addEventListener('scroll', handleScroll, { passive: true });

    return () => {
      window.removeEventListener('scroll', handleScroll);
      cancelAnimationFrame(rafId);
    };
  }, []);

  return scroll;
}

/**
 * useScrollDirection Hook
 * Only track scroll direction
 * 
 * @returns 'up' | 'down' | 'none'
 */
export function useScrollDirection(): 'up' | 'down' | 'none' {
  const [scrollDirection, setScrollDirection] = useState<'up' | 'down' | 'none'>('none');
  const [prevScrollY, setPrevScrollY] = useState(0);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    let rafId: number;

    const handleScroll = () => {
      rafId = requestAnimationFrame(() => {
        const currentScrollY = window.scrollY;

        if (currentScrollY > prevScrollY) {
          setScrollDirection('down');
        } else if (currentScrollY < prevScrollY) {
          setScrollDirection('up');
        }

        setPrevScrollY(currentScrollY);
      });
    };

    window.addEventListener('scroll', handleScroll, { passive: true });

    return () => {
      window.removeEventListener('scroll', handleScroll);
      cancelAnimationFrame(rafId);
    };
  }, [prevScrollY]);

  return scrollDirection;
}

/**
 * useWindowSize Hook
 * Simplified hook that only tracks window dimensions
 * 
 * @returns ViewportDimensions object
 */
export function useWindowSize(): ViewportDimensions {
  const [size, setSize] = useState<ViewportDimensions>(getViewportDimensions);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    let resizeTimeout: NodeJS.Timeout;

    const handleResize = () => {
      clearTimeout(resizeTimeout);
      resizeTimeout = setTimeout(() => {
        setSize(getViewportDimensions());
      }, 150);
    };

    window.addEventListener('resize', handleResize, { passive: true });

    return () => {
      window.removeEventListener('resize', handleResize);
      clearTimeout(resizeTimeout);
    };
  }, []);

  return size;
}

/**
 * Scroll to top utility
 */
export function scrollToTop(smooth = true): void {
  if (typeof window === 'undefined') return;

  window.scrollTo({
    top: 0,
    behavior: smooth ? 'smooth' : 'auto',
  });
}

/**
 * Scroll to bottom utility
 */
export function scrollToBottom(smooth = true): void {
  if (typeof window === 'undefined' || typeof document === 'undefined') return;

  window.scrollTo({
    top: document.documentElement.scrollHeight,
    behavior: smooth ? 'smooth' : 'auto',
  });
}

/**
 * Scroll to element utility
 */
export function scrollToElement(
  element: HTMLElement | string,
  options?: ScrollIntoViewOptions
): void {
  if (typeof window === 'undefined' || typeof document === 'undefined') return;

  const el =
    typeof element === 'string'
      ? document.querySelector(element)
      : element;

  if (el instanceof HTMLElement) {
    el.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
      ...options,
    });
  }
}

export default useViewport;
