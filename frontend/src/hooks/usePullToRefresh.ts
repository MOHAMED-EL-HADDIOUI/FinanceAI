/**
 * usePullToRefresh Hook
 * Phase 2B Week 6 - Day 3
 * 
 * Pull-to-refresh gesture for mobile
 */

import { useState, useRef, useCallback, useEffect } from 'react';

export type PullState = 'idle' | 'pulling' | 'releasing' | 'refreshing';

export interface PullToRefreshConfig {
  /**
   * Distance to trigger refresh (px)
   */
  threshold?: number;

  /**
   * Maximum pull distance (px)
   */
  maxPullDistance?: number;

  /**
   * Resistance factor (0-1, higher = more resistance)
   */
  resistance?: number;

  /**
   * Enable haptic feedback
   */
  hapticFeedback?: boolean;

  /**
   * Disable pull-to-refresh
   */
  disabled?: boolean;

  /**
   * Only allow pull from top of scroll container
   */
  onlyFromTop?: boolean;
}

export interface PullToRefreshHandlers {
  onRefresh: () => Promise<void> | void;
  onPullStart?: () => void;
  onPullMove?: (distance: number, progress: number) => void;
  onPullEnd?: () => void;
}

const DEFAULT_CONFIG: Required<PullToRefreshConfig> = {
  threshold: 80,
  maxPullDistance: 150,
  resistance: 0.5,
  hapticFeedback: true,
  disabled: false,
  onlyFromTop: true,
};

/**
 * usePullToRefresh Hook
 * 
 * @param handlers - Pull-to-refresh handlers
 * @param config - Pull-to-refresh configuration
 * @returns Hook state and handlers
 * 
 * @example
 * const { state, pullDistance, handlers } = usePullToRefresh({
 *   onRefresh: async () => {
 *     await fetchData();
 *   },
 * });
 * 
 * <div {...handlers} style={{ transform: `translateY(${pullDistance}px)` }}>
 *   {state === 'refreshing' && <Spinner />}
 *   Content
 * </div>
 */
export function usePullToRefresh(
  handlers: PullToRefreshHandlers,
  config: PullToRefreshConfig = {}
) {
  const mergedConfig = { ...DEFAULT_CONFIG, ...config };

  const [state, setState] = useState<PullState>('idle');
  const [pullDistance, setPullDistance] = useState(0);
  const [progress, setProgress] = useState(0);

  const startRef = useRef({ y: 0, scrollTop: 0 });
  const isPullingRef = useRef(false);
  const containerRef = useRef<HTMLElement | null>(null);

  // Calculate pull distance with resistance
  const calculatePullDistance = useCallback(
    (delta: number): number => {
      const { maxPullDistance, resistance } = mergedConfig;

      // Apply resistance curve
      const resistanceFactor = 1 - resistance;
      const distance = delta * resistanceFactor;

      // Cap at max distance
      return Math.min(distance, maxPullDistance);
    },
    [mergedConfig]
  );

  // Check if container is at top
  const isAtTop = useCallback((): boolean => {
    if (!mergedConfig.onlyFromTop) return true;

    const container = containerRef.current || window;
    const scrollTop =
      container === window
        ? window.scrollY || window.pageYOffset
        : (container as HTMLElement).scrollTop;

    return scrollTop <= 0;
  }, [mergedConfig.onlyFromTop]);

  // Start pulling
  const handleStart = useCallback(
    (y: number) => {
      if (mergedConfig.disabled || state === 'refreshing') return;

      if (!isAtTop()) return;

      const container = containerRef.current || window;
      const scrollTop =
        container === window
          ? window.scrollY || window.pageYOffset
          : (container as HTMLElement).scrollTop;

      startRef.current = { y, scrollTop };
      isPullingRef.current = true;

      setState('pulling');

      if (handlers.onPullStart) {
        handlers.onPullStart();
      }
    },
    [mergedConfig.disabled, state, isAtTop, handlers]
  );

  // Update pull distance
  const handleMove = useCallback(
    (y: number) => {
      if (!isPullingRef.current || state === 'refreshing') return;

      const delta = y - startRef.current.y;

      // Only pull down (positive delta)
      if (delta <= 0) {
        setPullDistance(0);
        setProgress(0);
        return;
      }

      // Check if still at top
      if (!isAtTop()) {
        isPullingRef.current = false;
        setPullDistance(0);
        setProgress(0);
        setState('idle');
        return;
      }

      const distance = calculatePullDistance(delta);
      const pullProgress = Math.min(distance / mergedConfig.threshold, 1);

      setPullDistance(distance);
      setProgress(pullProgress);

      // Update state based on threshold
      if (distance >= mergedConfig.threshold && state === 'pulling') {
        setState('releasing');

        // Haptic feedback when threshold reached
        if (mergedConfig.hapticFeedback && 'vibrate' in navigator) {
          navigator.vibrate(10);
        }
      } else if (distance < mergedConfig.threshold && state === 'releasing') {
        setState('pulling');
      }

      if (handlers.onPullMove) {
        handlers.onPullMove(distance, pullProgress);
      }
    },
    [state, isAtTop, calculatePullDistance, mergedConfig, handlers]
  );

  // End pulling
  const handleEnd = useCallback(async () => {
    if (!isPullingRef.current) return;

    isPullingRef.current = false;

    if (handlers.onPullEnd) {
      handlers.onPullEnd();
    }

    // Trigger refresh if threshold met
    if (pullDistance >= mergedConfig.threshold) {
      setState('refreshing');

      // Haptic feedback
      if (mergedConfig.hapticFeedback && 'vibrate' in navigator) {
        navigator.vibrate([50, 50, 50]);
      }

      try {
        await handlers.onRefresh();
      } catch (error) {
        console.error('Refresh error:', error);
      }

      // Reset after refresh
      setState('idle');
      setPullDistance(0);
      setProgress(0);
    } else {
      // Animate back to idle
      setState('idle');
      setPullDistance(0);
      setProgress(0);
    }
  }, [pullDistance, mergedConfig, handlers]);

  // Touch handlers
  const onTouchStart = useCallback(
    (e: React.TouchEvent) => {
      const touch = e.touches[0];
      handleStart(touch.clientY);
    },
    [handleStart]
  );

  const onTouchMove = useCallback(
    (e: React.TouchEvent) => {
      const touch = e.touches[0];
      handleMove(touch.clientY);

      // Prevent default scroll when pulling
      if (isPullingRef.current && pullDistance > 0) {
        e.preventDefault();
      }
    },
    [handleMove, pullDistance]
  );

  const onTouchEnd = useCallback(() => {
    handleEnd();
  }, [handleEnd]);

  // Mouse handlers (for desktop testing)
  const onMouseDown = useCallback(
    (e: React.MouseEvent) => {
      handleStart(e.clientY);
    },
    [handleStart]
  );

  const onMouseMove = useCallback(
    (e: React.MouseEvent) => {
      if (!isPullingRef.current) return;
      handleMove(e.clientY);
    },
    [handleMove]
  );

  const onMouseUp = useCallback(() => {
    handleEnd();
  }, [handleEnd]);

  // Ref callback to store container
  const setContainerRef = useCallback((element: HTMLElement | null) => {
    containerRef.current = element;
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isPullingRef.current = false;
    };
  }, []);

  return {
    // State
    state,
    pullDistance,
    progress,
    isRefreshing: state === 'refreshing',

    // Handlers
    handlers: {
      onTouchStart,
      onTouchMove,
      onTouchEnd,
      onMouseDown,
      onMouseMove,
      onMouseUp,
    },

    // Ref
    setContainerRef,

    // Manual controls
    refresh: handlers.onRefresh,
    reset: () => {
      setState('idle');
      setPullDistance(0);
      setProgress(0);
      isPullingRef.current = false;
    },
  };
}

export default usePullToRefresh;
