/**
 * MobileHeader Component
 * Phase 2B Week 6 - Day 1
 * 
 * Mobile-optimized header with hamburger menu, title, and actions
 */

'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { useIsMobile } from '../../hooks/useMediaQuery';
import './MobileHeader.css';

interface MobileHeaderProps {
  /**
   * Page title
   */
  title: string;

  /**
   * Show back button
   */
  showBack?: boolean;

  /**
   * Show hamburger menu button
   */
  showMenu?: boolean;

  /**
   * Custom back action
   */
  onBack?: () => void;

  /**
   * Menu click handler
   */
  onMenuClick?: () => void;

  /**
   * Right action button
   */
  rightAction?: {
    icon: React.ReactNode;
    onClick: () => void;
    label: string;
  };

  /**
   * Additional CSS class
   */
  className?: string;

  /**
   * Children (optional, for custom header content)
   */
  children?: React.ReactNode;
}

export const MobileHeader: React.FC<MobileHeaderProps> = ({
  title,
  showBack = false,
  showMenu = true,
  onBack,
  onMenuClick,
  rightAction,
  className = '',
  children,
}) => {
  const router = useRouter();
  const isMobile = useIsMobile();

  // Don't render on desktop
  if (!isMobile) {
    return null;
  }

  const handleBack = () => {
    if (onBack) {
      onBack();
    } else {
      router.back();
    }
  };

  return (
    <header className={`mobile-header ${className}`}>
      {/* Left Action */}
      <div className="mobile-header-left">
        {showBack && (
          <button
            className="mobile-header-btn touch-target"
            onClick={handleBack}
            aria-label="Go back"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M19 12H5M12 19l-7-7 7-7" />
            </svg>
          </button>
        )}

        {showMenu && !showBack && (
          <button
            className="mobile-header-btn touch-target"
            onClick={onMenuClick}
            aria-label="Open menu"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>
        )}
      </div>

      {/* Center Title */}
      <div className="mobile-header-center">
        {children || <h1 className="mobile-header-title">{title}</h1>}
      </div>

      {/* Right Action */}
      <div className="mobile-header-right">
        {rightAction && (
          <button
            className="mobile-header-btn touch-target"
            onClick={rightAction.onClick}
            aria-label={rightAction.label}
          >
            {rightAction.icon}
          </button>
        )}
      </div>
    </header>
  );
};

export default MobileHeader;
