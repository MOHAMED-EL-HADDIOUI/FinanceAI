/**
 * useLongPress Hook
 * Phase 2B Week 6 - Day 3
 * 
 * Detect long press gestures with configurable duration
 */

import { useRef, useCallback, useEffect } from 'react';

export interface LongPressEvent {
  x: number;
  y: number;
  duration: number;
}

export interface LongPressConfig {
  /**
   * Long press duration threshold (ms)
   */
  threshold?: number;

  /**
   * Movement tolerance (px) - if finger moves more than this, cancel
   */
  movementTolerance?: number;

  /**
   * Enable haptic feedback (vibration)
   */
  hapticFeedback?: boolean;

  /**
   * Prevent default behavior
   */
  preventDefault?: boolean;

  /**
   * Detect context menu (right-click)
   */
  detectContextMenu?: boolean;
}

export interface LongPressHandlers {
  onLongPress?: (event: LongPressEvent) => void;
  onLongPressStart?: (x: number, y: number) => void;
  onLongPressEnd?: () => void;
  onLongPressCancel?: () => void;
}

const DEFAULT_CONFIG: Required<LongPressConfig> = {
  threshold: 500,
  movementTolerance: 10,
  hapticFeedback: true,
  preventDefault: true,
  detectContextMenu: true,
};

/**
 * useLongPress Hook
 * 
 * @param handlers - Long press event handlers
 * @param config - Long press configuration
 * @returns ref object to attach to element
 * 
 * @example
 * const longPressHandlers = useLongPress({
 *   onLongPress: () => console.log('Long press detected'),
 * });
 * 
 * <button {...longPressHandlers}>Long press me</button>
 */
export function useLongPress(
  handlers: LongPressHandlers,
  config: LongPressConfig = {}
): {
  onTouchStart: (e: React.TouchEvent) => void;
  onTouchMove: (e: React.TouchEvent) => void;
  onTouchEnd: (e: React.TouchEvent) => void;
  onMouseDown: (e: React.MouseEvent) => void;
  onMouseMove: (e: React.MouseEvent) => void;
  onMouseUp: (e: React.MouseEvent) => void;
  onContextMenu?: (e: React.MouseEvent) => void;
} {
  const mergedConfig = { ...DEFAULT_CONFIG, ...config };
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const startRef = useRef({ x: 0, y: 0, time: 0 });
  const isPressing = useRef(false);
  const hasTriggered = useRef(false);

  const cancel = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }

    if (isPressing.current && !hasTriggered.current && handlers.onLongPressCancel) {
      handlers.onLongPressCancel();
    }

    isPressing.current = false;
    hasTriggered.current = false;
  }, [handlers]);

  const handleStart = useCallback(
    (x: number, y: number) => {
      startRef.current = { x, y, time: Date.now() };
      isPressing.current = true;
      hasTriggered.current = false;

      if (handlers.onLongPressStart) {
        handlers.onLongPressStart(x, y);
      }

      // Set timeout for long press
      timeoutRef.current = setTimeout(() => {
        if (!isPressing.current) return;

        hasTriggered.current = true;

        // Haptic feedback
        if (mergedConfig.hapticFeedback && 'vibrate' in navigator) {
          navigator.vibrate(50);
        }

        // Call handler
        if (handlers.onLongPress) {
          const duration = Date.now() - startRef.current.time;
          handlers.onLongPress({
            x: startRef.current.x,
            y: startRef.current.y,
            duration,
          });
        }
      }, mergedConfig.threshold);
    },
    [handlers, mergedConfig]
  );

  const handleMove = useCallback(
    (x: number, y: number) => {
      if (!isPressing.current) return;

      // Check if movement exceeds tolerance
      const deltaX = Math.abs(x - startRef.current.x);
      const deltaY = Math.abs(y - startRef.current.y);
      const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);

      if (distance > mergedConfig.movementTolerance) {
        cancel();
      }
    },
    [cancel, mergedConfig.movementTolerance]
  );

  const handleEnd = useCallback(() => {
    if (isPressing.current && !hasTriggered.current) {
      cancel();
    } else if (hasTriggered.current && handlers.onLongPressEnd) {
      handlers.onLongPressEnd();
    }

    isPressing.current = false;
  }, [cancel, handlers]);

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
      handleEnd();
    },
    [mergedConfig.preventDefault, handleEnd]
  );

  // Mouse handlers
  const onMouseDown = useCallback(
    (e: React.MouseEvent) => {
      // Ignore right-click if context menu detection is enabled
      if (e.button === 2 && mergedConfig.detectContextMenu) {
        return;
      }
      handleStart(e.clientX, e.clientY);
    },
    [handleStart, mergedConfig.detectContextMenu]
  );

  const onMouseMove = useCallback(
    (e: React.MouseEvent) => {
      handleMove(e.clientX, e.clientY);
    },
    [handleMove]
  );

  const onMouseUp = useCallback(() => {
    handleEnd();
  }, [handleEnd]);

  // Context menu handler (right-click)
  const onContextMenu = mergedConfig.detectContextMenu
    ? useCallback(
        (e: React.MouseEvent) => {
          e.preventDefault();
          handleStart(e.clientX, e.clientY);
          
          // Trigger immediately on right-click
          setTimeout(() => {
            if (isPressing.current && handlers.onLongPress) {
              hasTriggered.current = true;
              
              if (mergedConfig.hapticFeedback && 'vibrate' in navigator) {
                navigator.vibrate(50);
              }

              handlers.onLongPress({
                x: e.clientX,
                y: e.clientY,
                duration: 0,
              });
            }
          }, 0);
        },
        [handleStart, handlers, mergedConfig.hapticFeedback]
      )
    : undefined;

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cancel();
    };
  }, [cancel]);

  const result = {
    onTouchStart,
    onTouchMove,
    onTouchEnd,
    onMouseDown,
    onMouseMove,
    onMouseUp,
  };

  if (onContextMenu) {
    return { ...result, onContextMenu };
  }

  return result;
}

export default useLongPress;
