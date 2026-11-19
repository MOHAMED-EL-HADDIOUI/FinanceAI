/**
 * TouchFeedback Component
 * Phase 2B Week 6 - Day 3
 * 
 * Visual and haptic feedback for touch interactions
 */

import React, { useState, useCallback, useRef } from 'react';
import './TouchFeedback.css';

export type FeedbackType = 'ripple' | 'scale' | 'highlight' | 'bounce';
export type HapticPattern = 'light' | 'medium' | 'heavy' | 'success' | 'error' | 'warning';

const HAPTIC_PATTERNS: Record<HapticPattern, number | number[]> = {
  light: 10,
  medium: 20,
  heavy: 50,
  success: [50, 50, 50],
  error: [50, 100, 50],
  warning: [30, 30, 30, 30],
};

export interface TouchFeedbackProps {
  /**
   * Visual feedback type
   */
  type?: FeedbackType;

  /**
   * Haptic feedback pattern
   */
  haptic?: HapticPattern | false;

  /**
   * Disable all feedback
   */
  disabled?: boolean;

  /**
   * Click handler
   */
  onClick?: (e: React.MouseEvent | React.TouchEvent) => void;

  /**
   * Children
   */
  children: React.ReactNode;

  /**
   * Additional CSS class
   */
  className?: string;

  /**
   * Custom ripple color
   */
  rippleColor?: string;
}

export const TouchFeedback: React.FC<TouchFeedbackProps> = ({
  type = 'ripple',
  haptic = 'light',
  disabled = false,
  onClick,
  children,
  className = '',
  rippleColor = 'rgba(0, 0, 0, 0.1)',
}) => {
  const [ripples, setRipples] = useState<{ x: number; y: number; id: number }[]>([]);
  const containerRef = useRef<HTMLDivElement>(null);
  const rippleIdRef = useRef(0);

  // Trigger haptic feedback
  const triggerHaptic = useCallback(() => {
    if (!haptic || disabled || !('vibrate' in navigator)) return;

    const pattern = HAPTIC_PATTERNS[haptic];
    navigator.vibrate(pattern);
  }, [haptic, disabled]);

  // Handle ripple effect
  const handleRipple = useCallback(
    (clientX: number, clientY: number) => {
      if (!containerRef.current || type !== 'ripple') return;

      const rect = containerRef.current.getBoundingClientRect();
      const x = clientX - rect.left;
      const y = clientY - rect.top;

      const id = rippleIdRef.current++;
      setRipples((prev) => [...prev, { x, y, id }]);

      // Remove ripple after animation
      setTimeout(() => {
        setRipples((prev) => prev.filter((r) => r.id !== id));
      }, 600);
    },
    [type]
  );

  // Handle touch/click
  const handleInteraction = useCallback(
    (e: React.MouseEvent | React.TouchEvent) => {
      if (disabled) return;

      // Get coordinates
      let clientX: number, clientY: number;
      if ('touches' in e) {
        const touch = e.touches[0] || e.changedTouches[0];
        clientX = touch.clientX;
        clientY = touch.clientY;
      } else {
        clientX = e.clientX;
        clientY = e.clientY;
      }

      // Trigger haptic feedback
      triggerHaptic();

      // Trigger ripple
      if (type === 'ripple') {
        handleRipple(clientX, clientY);
      }

      // Call onClick handler
      if (onClick) {
        onClick(e);
      }
    },
    [disabled, triggerHaptic, type, handleRipple, onClick]
  );

  return (
    <div
      ref={containerRef}
      className={`
        touch-feedback
        touch-feedback-${type}
        ${disabled ? 'touch-feedback-disabled' : ''}
        ${className}
      `}
      onClick={handleInteraction}
      onTouchStart={type === 'ripple' ? handleInteraction : undefined}
    >
      {children}

      {/* Ripple effects */}
      {type === 'ripple' && (
        <div className="touch-feedback-ripples" aria-hidden="true">
          {ripples.map((ripple) => (
            <span
              key={ripple.id}
              className="touch-feedback-ripple"
              style={{
                left: ripple.x,
                top: ripple.y,
                background: rippleColor,
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
};

/**
 * Utility hook for manual haptic feedback
 */
export function useHapticFeedback() {
  const vibrate = useCallback((pattern: HapticPattern) => {
    if (!('vibrate' in navigator)) return;

    const vibrationPattern = HAPTIC_PATTERNS[pattern];
    navigator.vibrate(vibrationPattern);
  }, []);

  return { vibrate };
}

/**
 * Example usage:
 * 
 * <TouchFeedback type="ripple" haptic="medium" onClick={handleClick}>
 *   <button>Click me</button>
 * </TouchFeedback>
 * 
 * // Or use hook directly
 * const { vibrate } = useHapticFeedback();
 * vibrate('success');
 */

export default TouchFeedback;
