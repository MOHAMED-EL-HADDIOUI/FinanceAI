/**
 * SwipeableCard Component
 * Phase 2B Week 6 - Day 3
 * 
 * Card with swipe-to-delete and swipe-to-archive gestures
 */

import React, { useState, useRef, useCallback } from 'react';
import { useSwipe } from '../../hooks/useSwipe';
import './SwipeableCard.css';

export interface SwipeAction {
  /**
   * Action label
   */
  label: string;

  /**
   * Action icon
   */
  icon?: React.ReactNode;

  /**
   * Action color
   */
  color: string;

  /**
   * Action handler
   */
  onAction: () => void;
}

export interface SwipeableCardProps {
  /**
   * Card children content
   */
  children: React.ReactNode;

  /**
   * Left swipe action (e.g., Archive)
   */
  leftAction?: SwipeAction;

  /**
   * Right swipe action (e.g., Delete)
   */
  rightAction?: SwipeAction;

  /**
   * Swipe threshold (0-1, default 0.4)
   */
  threshold?: number;

  /**
   * Disable swipe
   */
  disabled?: boolean;

  /**
   * Additional CSS class
   */
  className?: string;

  /**
   * Callback when card is swiped away
   */
  onRemove?: () => void;
}

export const SwipeableCard: React.FC<SwipeableCardProps> = ({
  children,
  leftAction,
  rightAction,
  threshold = 0.4,
  disabled = false,
  className = '',
  onRemove,
}) => {
  const [translateX, setTranslateX] = useState(0);
  const [isRemoving, setIsRemoving] = useState(false);
  const cardRef = useRef<HTMLDivElement>(null);
  const maxSwipeRef = useRef(0);

  // Get max swipe distance
  const getMaxSwipe = useCallback(() => {
    if (!cardRef.current) return 150;
    maxSwipeRef.current = cardRef.current.offsetWidth * 0.7;
    return maxSwipeRef.current;
  }, []);

  // Handle swipe
  const swipeHandlers = useSwipe(
    {
      onSwipeStart: () => {
        getMaxSwipe();
      },
      onSwipeMove: (_x, _y, deltaX) => {
        if (disabled || isRemoving) return;

        // Only allow swipe if action exists
        if (deltaX > 0 && !leftAction) return;
        if (deltaX < 0 && !rightAction) return;

        // Apply resistance
        const maxSwipe = maxSwipeRef.current || 150;
        const resistance = 0.7;
        const newTranslate = deltaX * resistance;

        // Cap at max swipe
        const cappedTranslate = Math.max(
          -maxSwipe,
          Math.min(maxSwipe, newTranslate)
        );

        setTranslateX(cappedTranslate);
      },
      onSwipeEnd: () => {
        if (disabled || isRemoving) return;

        const maxSwipe = maxSwipeRef.current || 150;
        const swipeThreshold = maxSwipe * threshold;

        // Check if threshold met
        if (Math.abs(translateX) >= swipeThreshold) {
          // Execute action
          if (translateX > 0 && leftAction) {
            executeAction('left', leftAction);
          } else if (translateX < 0 && rightAction) {
            executeAction('right', rightAction);
          } else {
            // Snap back
            setTranslateX(0);
          }
        } else {
          // Snap back
          setTranslateX(0);
        }
      },
    },
    {
      trackMovement: true,
      preventDefault: false,
    }
  );

  // Execute action
  const executeAction = useCallback(
    (direction: 'left' | 'right', action: SwipeAction) => {
      // Slide card off screen
      const maxSwipe = maxSwipeRef.current || 150;
      setTranslateX(direction === 'left' ? maxSwipe * 2 : -maxSwipe * 2);
      setIsRemoving(true);

      // Haptic feedback
      if ('vibrate' in navigator) {
        navigator.vibrate([50, 100]);
      }

      // Execute action after animation
      setTimeout(() => {
        action.onAction();
        if (onRemove) {
          onRemove();
        }
      }, 300);
    },
    [onRemove]
  );

  return (
    <div className="swipeable-card-container">
      {/* Background Actions */}
      <div className="swipeable-card-background">
        {/* Left Action */}
        {leftAction && translateX > 0 && (
          <div
            className="swipeable-card-action left"
            style={{ background: leftAction.color }}
          >
            {leftAction.icon && (
              <div className="swipeable-card-action-icon">
                {leftAction.icon}
              </div>
            )}
            <span className="swipeable-card-action-label">
              {leftAction.label}
            </span>
          </div>
        )}

        {/* Right Action */}
        {rightAction && translateX < 0 && (
          <div
            className="swipeable-card-action right"
            style={{ background: rightAction.color }}
          >
            {rightAction.icon && (
              <div className="swipeable-card-action-icon">
                {rightAction.icon}
              </div>
            )}
            <span className="swipeable-card-action-label">
              {rightAction.label}
            </span>
          </div>
        )}
      </div>

      {/* Card Content */}
      <div
        ref={cardRef}
        className={`swipeable-card ${isRemoving ? 'removing' : ''} ${className}`}
        {...(disabled ? {} : swipeHandlers)}
        style={{
          transform: `translateX(${translateX}px)`,
          transition: translateX === 0 || isRemoving ? 'transform 0.3s ease' : 'none',
        }}
      >
        {children}
      </div>
    </div>
  );
};

/**
 * Example usage:
 * 
 * <SwipeableCard
 *   leftAction={{
 *     label: 'Archive',
 *     icon: <ArchiveIcon />,
 *     color: '#4CAF50',
 *     onAction: handleArchive,
 *   }}
 *   rightAction={{
 *     label: 'Delete',
 *     icon: <DeleteIcon />,
 *     color: '#F44336',
 *     onAction: handleDelete,
 *   }}
 *   onRemove={() => console.log('Card removed')}
 * >
 *   <div className="card-content">
 *     <h3>Card Title</h3>
 *     <p>Card description</p>
 *   </div>
 * </SwipeableCard>
 */

export default SwipeableCard;
