/**
 * SwipeNavigation Component
 * Phase 2B Week 6 - Day 2
 * 
 * Horizontal swipe navigation between pages
 */

'use client';

import React, { useRef, useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useIsMobile } from '../../hooks/useMediaQuery';
import './SwipeNavigation.css';

export interface SwipeNavigationProps {
  /**
   * Pages/routes to navigate between
   */
  pages: {
    id: string;
    path: string;
    component: React.ReactNode;
  }[];

  /**
   * Current active page index
   */
  activePage?: number;

  /**
   * Page change handler
   */
  onPageChange?: (pageIndex: number) => void;

  /**
   * Enable infinite loop (last -> first)
   */
  infinite?: boolean;

  /**
   * Swipe threshold (0-1, default 0.3)
   */
  threshold?: number;

  /**
   * Animation duration (ms)
   */
  duration?: number;

  /**
   * Disable swipe navigation
   */
  disabled?: boolean;

  /**
   * Additional CSS class
   */
  className?: string;
}

export const SwipeNavigation: React.FC<SwipeNavigationProps> = ({
  pages,
  activePage: controlledActivePage = 0,
  onPageChange,
  infinite = false,
  threshold = 0.3,
  duration = 300,
  disabled = false,
  className = '',
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [activePage, setActivePage] = useState(controlledActivePage);
  const [isDragging, setIsDragging] = useState(false);
  const [startX, setStartX] = useState(0);
  const [currentX, setCurrentX] = useState(0);
  const [translateX, setTranslateX] = useState(0);
  const isMobile = useIsMobile();
  const router = useRouter();

  // Sync with controlled prop
  useEffect(() => {
    setActivePage(controlledActivePage);
  }, [controlledActivePage]);

  // Calculate translate offset
  const getTranslateX = useCallback(
    (pageIndex: number, dragOffset: number = 0) => {
      if (!containerRef.current) return 0;
      const containerWidth = containerRef.current.offsetWidth;
      return -pageIndex * containerWidth + dragOffset;
    },
    []
  );

  // Update translate on page change
  useEffect(() => {
    if (!isDragging) {
      setTranslateX(getTranslateX(activePage));
    }
  }, [activePage, isDragging, getTranslateX]);

  // Handle touch start
  const handleTouchStart = (e: React.TouchEvent) => {
    if (disabled || !isMobile) return;

    setIsDragging(true);
    setStartX(e.touches[0].clientX);
    setCurrentX(e.touches[0].clientX);
  };

  // Handle touch move
  const handleTouchMove = (e: React.TouchEvent) => {
    if (!isDragging) return;

    const x = e.touches[0].clientX;
    setCurrentX(x);

    const diff = x - startX;
    const newTranslate = getTranslateX(activePage, diff);

    // Resistance at edges
    const containerWidth = containerRef.current?.offsetWidth || 0;
    const isAtStart = activePage === 0 && diff > 0;
    const isAtEnd = activePage === pages.length - 1 && diff < 0;

    if ((isAtStart || isAtEnd) && !infinite) {
      // Apply resistance
      setTranslateX(newTranslate * 0.3);
    } else {
      setTranslateX(newTranslate);
    }
  };

  // Handle touch end
  const handleTouchEnd = () => {
    if (!isDragging) return;

    setIsDragging(false);

    const diff = currentX - startX;
    const containerWidth = containerRef.current?.offsetWidth || 0;
    const swipeThreshold = containerWidth * threshold;

    let newPage = activePage;

    // Swipe left (next page)
    if (diff < -swipeThreshold && activePage < pages.length - 1) {
      newPage = activePage + 1;
    }
    // Swipe right (previous page)
    else if (diff > swipeThreshold && activePage > 0) {
      newPage = activePage - 1;
    }
    // Infinite loop
    else if (infinite) {
      if (diff < -swipeThreshold && activePage === pages.length - 1) {
        newPage = 0;
      } else if (diff > swipeThreshold && activePage === 0) {
        newPage = pages.length - 1;
      }
    }

    // Update page
    if (newPage !== activePage) {
      setActivePage(newPage);

      // Callback
      if (onPageChange) {
        onPageChange(newPage);
      }

      // Navigate
      router.push(pages[newPage].path);

      // Haptic feedback
      if ('vibrate' in navigator) {
        navigator.vibrate(10);
      }
    }

    // Reset translate
    setTranslateX(getTranslateX(newPage));
  };

  // Don't render on desktop
  if (!isMobile) {
    return <>{pages[activePage]?.component}</>;
  }

  return (
    <div className={`swipe-navigation ${className}`}>
      <div
        ref={containerRef}
        className="swipe-navigation-container"
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        style={{
          transform: `translateX(${translateX}px)`,
          transition: isDragging ? 'none' : `transform ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
        }}
      >
        {pages.map((page, index) => (
          <div
            key={page.id}
            className={`swipe-navigation-page ${
              index === activePage ? 'active' : ''
            }`}
            aria-hidden={index !== activePage}
          >
            {page.component}
          </div>
        ))}
      </div>

      {/* Page Indicators */}
      {pages.length > 1 && (
        <div className="swipe-navigation-indicators">
          {pages.map((page, index) => (
            <button
              key={page.id}
              className={`swipe-navigation-indicator ${
                index === activePage ? 'active' : ''
              }`}
              onClick={() => {
                setActivePage(index);
                if (onPageChange) onPageChange(index);
                router.push(page.path);
              }}
              aria-label={`Go to page ${index + 1}`}
              aria-current={index === activePage ? 'page' : undefined}
            />
          ))}
        </div>
      )}
    </div>
  );
};

/**
 * Example usage:
 * 
 * const pages = [
 *   {
 *     id: 'home',
 *     path: '/home',
 *     component: <HomePage />,
 *   },
 *   {
 *     id: 'discover',
 *     path: '/discover',
 *     component: <DiscoverPage />,
 *   },
 *   {
 *     id: 'library',
 *     path: '/library',
 *     component: <LibraryPage />,
 *   },
 * ];
 * 
 * <SwipeNavigation pages={pages} />
 */

export default SwipeNavigation;
