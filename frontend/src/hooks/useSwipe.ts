/**
 * useSwipe Hook
 * Phase 2B Week 6 - Day 3
 * 
 * Advanced swipe gesture detection with configurable thresholds
 */

import { useRef, useCallback, useEffect } from 'react';

export type SwipeDirection = 'left' | 'right' | 'up' | 'down';

export interface SwipeEvent {
  direction: SwipeDirection;
  distance: number;
  velocity: number;
  duration: number;
  startX: number;
  startY: number;
  endX: number;
  endY: number;
}

export interface SwipeConfig {
  /**
   * Minimum swipe distance (px)
   */
  minDistance?: number;

  /**
   * Minimum swipe velocity (px/ms)
   */
  minVelocity?: number;

  /**
   * Maximum swipe duration (ms)
   */
  maxDuration?: number;

  /**
   * Angle threshold for directional swipe (degrees)
   */
  angleThreshold?: number;

  /**
   * Prevent default behavior
   */
  preventDefault?: boolean;

  /**
   * Track all movements (not just end)
   */
  trackMovement?: boolean;
}

export interface SwipeHandlers {
  onSwipe?: (event: SwipeEvent) => void;
  onSwipeLeft?: (event: SwipeEvent) => void;
  onSwipeRight?: (event: SwipeEvent) => void;
  onSwipeUp?: (event: SwipeEvent) => void;
  onSwipeDown?: (event: SwipeEvent) => void;
  onSwipeStart?: (x: number, y: number) => void;
  onSwipeMove?: (x: number, y: number, deltaX: number, deltaY: number) => void;
  onSwipeEnd?: () => void;
}

const DEFAULT_CONFIG: Required<SwipeConfig> = {
  minDistance: 50,
  minVelocity: 0.3,
  maxDuration: 500,
  angleThreshold: 45,
  preventDefault: true,
  trackMovement: false,
};

/**
 * useSwipe Hook
 * 
 * @param handlers - Swipe event handlers
 * @param config - Swipe configuration
 * @returns ref object to attach to element
 * 
 * @example
 * const swipeHandlers = useSwipe({
 *   onSwipeLeft: () => console.log('Swiped left'),
 *   onSwipeRight: () => console.log('Swiped right'),
 * });
 * 
 * <div {...swipeHandlers}>Swipeable content</div>
 */
export function useSwipe(
  handlers: SwipeHandlers,
  config: SwipeConfig = {}
): {
  onTouchStart: (e: React.TouchEvent) => void;
  onTouchMove: (e: React.TouchEvent) => void;
  onTouchEnd: (e: React.TouchEvent) => void;
  onMouseDown: (e: React.MouseEvent) => void;
  onMouseMove: (e: React.MouseEvent) => void;
  onMouseUp: (e: React.MouseEvent) => void;
} {
  const mergedConfig = { ...DEFAULT_CONFIG, ...config };
  const startRef = useRef({ x: 0, y: 0, time: 0 });
  const isDraggingRef = useRef(false);

  const getDirection = useCallback(
    (deltaX: number, deltaY: number): SwipeDirection | null => {
      const angle = Math.abs(Math.atan2(deltaY, deltaX) * (180 / Math.PI));

      // Horizontal swipe
      if (angle < mergedConfig.angleThreshold || angle > 180 - mergedConfig.angleThreshold) {
        return deltaX > 0 ? 'right' : 'left';
      }
      // Vertical swipe
      else if (angle > 90 - mergedConfig.angleThreshold && angle < 90 + mergedConfig.angleThreshold) {
        return deltaY > 0 ? 'down' : 'up';
      }

      return null;
    },
    [mergedConfig.angleThreshold]
  );

  const handleStart = useCallback(
    (x: number, y: number) => {
      startRef.current = { x, y, time: Date.now() };
      isDraggingRef.current = true;

      if (handlers.onSwipeStart) {
        handlers.onSwipeStart(x, y);
      }
    },
    [handlers]
  );

  const handleMove = useCallback(
    (x: number, y: number) => {
      if (!isDraggingRef.current || !mergedConfig.trackMovement) return;

      const deltaX = x - startRef.current.x;
      const deltaY = y - startRef.current.y;

      if (handlers.onSwipeMove) {
        handlers.onSwipeMove(x, y, deltaX, deltaY);
      }
    },
    [handlers, mergedConfig.trackMovement]
  );

  const handleEnd = useCallback(
    (x: number, y: number) => {
      if (!isDraggingRef.current) return;

      isDraggingRef.current = false;

      const deltaX = x - startRef.current.x;
      const deltaY = y - startRef.current.y;
      const duration = Date.now() - startRef.current.time;
      const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
      const velocity = distance / duration;

      // Check thresholds
      if (
        distance < mergedConfig.minDistance ||
        velocity < mergedConfig.minVelocity ||
        duration > mergedConfig.maxDuration
      ) {
        if (handlers.onSwipeEnd) {
          handlers.onSwipeEnd();
        }
        return;
      }

      // Determine direction
      const direction = getDirection(deltaX, deltaY);
      if (!direction) {
        if (handlers.onSwipeEnd) {
          handlers.onSwipeEnd();
        }
        return;
      }

      // Create swipe event
      const swipeEvent: SwipeEvent = {
        direction,
        distance,
        velocity,
        duration,
        startX: startRef.current.x,
        startY: startRef.current.y,
        endX: x,
        endY: y,
      };

      // Call handlers
      if (handlers.onSwipe) {
        handlers.onSwipe(swipeEvent);
      }

      switch (direction) {
        case 'left':
          if (handlers.onSwipeLeft) handlers.onSwipeLeft(swipeEvent);
          break;
        case 'right':
          if (handlers.onSwipeRight) handlers.onSwipeRight(swipeEvent);
          break;
        case 'up':
          if (handlers.onSwipeUp) handlers.onSwipeUp(swipeEvent);
          break;
        case 'down':
          if (handlers.onSwipeDown) handlers.onSwipeDown(swipeEvent);
          break;
      }

      if (handlers.onSwipeEnd) {
        handlers.onSwipeEnd();
      }
    },
    [handlers, mergedConfig, getDirection]
  );

  // Touch handlers
  const onTouchStart = useCallback(
    (e: React.TouchEvent) => {
      if (mergedConfig.preventDefault) {
        e.preventDefault();
      }
      const touch = e.touches[0];
      handleStart(touch.clientX, touch.clientY);
    },
    [mergedConfig.preventDefault, handleStart]
  );

  const onTouchMove = useCallback(
    (e: React.TouchEvent) => {
      if (mergedConfig.preventDefault) {
        e.preventDefault();
      }
      const touch = e.touches[0];
      handleMove(touch.clientX, touch.clientY);
    },
    [mergedConfig.preventDefault, handleMove]
  );

  const onTouchEnd = useCallback(
    (e: React.TouchEvent) => {
      if (mergedConfig.preventDefault) {
        e.preventDefault();
      }
      const touch = e.changedTouches[0];
      handleEnd(touch.clientX, touch.clientY);
    },
    [mergedConfig.preventDefault, handleEnd]
  );

  // Mouse handlers (for desktop testing)
  const onMouseDown = useCallback(
    (e: React.MouseEvent) => {
      handleStart(e.clientX, e.clientY);
    },
    [handleStart]
  );

  const onMouseMove = useCallback(
    (e: React.MouseEvent) => {
      if (!isDraggingRef.current) return;
      handleMove(e.clientX, e.clientY);
    },
    [handleMove]
  );

  const onMouseUp = useCallback(
    (e: React.MouseEvent) => {
      handleEnd(e.clientX, e.clientY);
    },
    [handleEnd]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isDraggingRef.current = false;
    };
  }, []);

  return {
    onTouchStart,
    onTouchMove,
    onTouchEnd,
    onMouseDown,
    onMouseMove,
    onMouseUp,
  };
}

/**
 * Simplified swipe hooks for common use cases
 */

export function useSwipeLeft(onSwipeLeft: () => void, config?: SwipeConfig) {
  return useSwipe({ onSwipeLeft: () => onSwipeLeft() }, config);
}

export function useSwipeRight(onSwipeRight: () => void, config?: SwipeConfig) {
  return useSwipe({ onSwipeRight: () => onSwipeRight() }, config);
}

export function useSwipeUp(onSwipeUp: () => void, config?: SwipeConfig) {
  return useSwipe({ onSwipeUp: () => onSwipeUp() }, config);
}

export function useSwipeDown(onSwipeDown: () => void, config?: SwipeConfig) {
  return useSwipe({ onSwipeDown: () => onSwipeDown() }, config);
}

export default useSwipe;
