/**
 * FloatingActionButton Component
 * Phase 2B Week 6 - Day 3
 * 
 * Material Design FAB with extended variant
 */

import React, { useState, useEffect } from 'react';
import { useScrollDirection } from '../../hooks/useViewport';
import './FloatingActionButton.css';

export type FABPosition = 'bottom-right' | 'bottom-left' | 'bottom-center';
export type FABSize = 'small' | 'medium' | 'large';

export interface FloatingActionButtonProps {
  /**
   * FAB icon
   */
  icon: React.ReactNode;

  /**
   * Extended label (optional)
   */
  label?: string;

  /**
   * Click handler
   */
  onClick: () => void;

  /**
   * Position
   */
  position?: FABPosition;

  /**
   * Size
   */
  size?: FABSize;

  /**
   * Extended state (show label)
   */
  extended?: boolean;

  /**
   * Auto-hide on scroll down
   */
  autoHide?: boolean;

  /**
   * Additional CSS class
   */
  className?: string;

  /**
   * Disabled state
   */
  disabled?: boolean;

  /**
   * Color scheme
   */
  color?: 'primary' | 'secondary' | 'success' | 'danger';
}

export const FloatingActionButton: React.FC<FloatingActionButtonProps> = ({
  icon,
  label,
  onClick,
  position = 'bottom-right',
  size = 'medium',
  extended = false,
  autoHide = true,
  className = '',
  disabled = false,
  color = 'primary',
}) => {
  const [isVisible, setIsVisible] = useState(true);
  const [isExtended, setIsExtended] = useState(extended);
  const scrollDirection = useScrollDirection();

  // Auto-hide on scroll down
  useEffect(() => {
    if (!autoHide) return;

    if (scrollDirection === 'down') {
      setIsVisible(false);
      setIsExtended(false);
    } else if (scrollDirection === 'up') {
      setIsVisible(true);
      setIsExtended(extended);
    }
  }, [scrollDirection, autoHide, extended]);

  // Handle click
  const handleClick = () => {
    if (disabled) return;

    // Haptic feedback
    if ('vibrate' in navigator) {
      navigator.vibrate(10);
    }

    onClick();
  };

  return (
    <button
      className={`
        fab
        fab-${position}
        fab-${size}
        fab-${color}
        ${isExtended ? 'fab-extended' : ''}
        ${!isVisible ? 'fab-hidden' : ''}
        ${disabled ? 'fab-disabled' : ''}
        ${className}
      `}
      onClick={handleClick}
      disabled={disabled}
      aria-label={label || 'Floating action button'}
    >
      {/* Icon */}
      <span className="fab-icon">{icon}</span>

      {/* Extended Label */}
      {label && isExtended && (
        <span className="fab-label">{label}</span>
      )}
    </button>
  );
};

/**
 * Predefined FAB icons
 */
export const FABIcons = {
  Plus: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  ),

  Edit: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
    </svg>
  ),

  Camera: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
      <circle cx="12" cy="13" r="4" />
    </svg>
  ),

  Share: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="18" cy="5" r="3" />
      <circle cx="6" cy="12" r="3" />
      <circle cx="18" cy="19" r="3" />
      <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
      <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
    </svg>
  ),

  Upload: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="17 8 12 3 7 8" />
      <line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  ),

  Message: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  ),
};

/**
 * Example usage:
 * 
 * <FloatingActionButton
 *   icon={<FABIcons.Plus />}
 *   label="New Document"
 *   extended
 *   position="bottom-right"
 *   onClick={handleNewDocument}
 *   autoHide
 * />
 */

export default FloatingActionButton;
