/**
 * BottomTabBar Component
 * Phase 2B Week 6 - Day 2
 * 
 * iOS-style bottom navigation with 5 tabs
 */

import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useIsMobile } from '../../hooks/useMediaQuery';
import './BottomTabBar.css';

export interface TabItem {
  /**
   * Unique tab identifier
   */
  id: string;

  /**
   * Tab label
   */
  label: string;

  /**
   * Tab icon (React element)
   */
  icon: React.ReactNode;

  /**
   * Active icon (optional, shown when tab is active)
   */
  activeIcon?: React.ReactNode;

  /**
   * Route path
   */
  path: string;

  /**
   * Badge count (notifications, etc.)
   */
  badge?: number;

  /**
   * Badge color
   */
  badgeColor?: 'primary' | 'danger' | 'success' | 'warning';

  /**
   * Disabled state
   */
  disabled?: boolean;
}

export interface BottomTabBarProps {
  /**
   * Tab items (max 5 recommended)
   */
  tabs: TabItem[];

  /**
   * Custom active tab (controlled mode)
   */
  activeTab?: string;

  /**
   * Tab change handler
   */
  onTabChange?: (tabId: string) => void;

  /**
   * Hide labels on all tabs (icon-only)
   */
  hideLabels?: boolean;

  /**
   * Additional CSS class
   */
  className?: string;
}

export const BottomTabBar: React.FC<BottomTabBarProps> = ({
  tabs,
  activeTab: controlledActiveTab,
  onTabChange,
  hideLabels = false,
  className = '',
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  const isMobile = useIsMobile();

  // Internal active tab state
  const [activeTab, setActiveTab] = useState<string>(
    controlledActiveTab || tabs[0]?.id || ''
  );

  // Sync active tab with location
  useEffect(() => {
    const matchedTab = tabs.find((tab) =>
      location.pathname.startsWith(tab.path)
    );
    if (matchedTab) {
      setActiveTab(matchedTab.id);
    }
  }, [location.pathname, tabs]);

  // Sync with controlled prop
  useEffect(() => {
    if (controlledActiveTab) {
      setActiveTab(controlledActiveTab);
    }
  }, [controlledActiveTab]);

  // Don't render on desktop
  if (!isMobile) {
    return null;
  }

  const handleTabClick = (tab: TabItem) => {
    if (tab.disabled) return;

    // Update active tab
    setActiveTab(tab.id);

    // Call callback
    if (onTabChange) {
      onTabChange(tab.id);
    }

    // Navigate to route
    navigate(tab.path);

    // Haptic feedback on iOS
    if ('vibrate' in navigator) {
      navigator.vibrate(10);
    }
  };

  return (
    <nav
      className={`bottom-tab-bar ${className}`}
      role="navigation"
      aria-label="Main navigation"
    >
      <div className="bottom-tab-bar-inner">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          const showIcon = isActive && tab.activeIcon ? tab.activeIcon : tab.icon;

          return (
            <button
              key={tab.id}
              className={`
                bottom-tab-item
                ${isActive ? 'active' : ''}
                ${tab.disabled ? 'disabled' : ''}
              `}
              onClick={() => handleTabClick(tab)}
              disabled={tab.disabled}
              aria-label={tab.label}
              aria-current={isActive ? 'page' : undefined}
            >
              {/* Icon */}
              <div className="bottom-tab-icon">
                {showIcon}

                {/* Badge */}
                {tab.badge !== undefined && tab.badge > 0 && (
                  <span
                    className={`bottom-tab-badge ${tab.badgeColor || 'primary'}`}
                    aria-label={`${tab.badge} notifications`}
                  >
                    {tab.badge > 99 ? '99+' : tab.badge}
                  </span>
                )}
              </div>

              {/* Label */}
              {!hideLabels && (
                <span className="bottom-tab-label">{tab.label}</span>
              )}

              {/* Active indicator */}
              {isActive && <div className="bottom-tab-indicator" />}
            </button>
          );
        })}
      </div>
    </nav>
  );
};

/**
 * Predefined icon components
 */
export const TabIcons = {
  Home: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
      <polyline points="9 22 9 12 15 12 15 22" />
    </svg>
  ),
  
  Documents: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" />
      <polyline points="13 2 13 9 20 9" />
    </svg>
  ),
  
  Notifications: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
      <path d="M13.73 21a2 2 0 0 1-3.46 0" />
    </svg>
  ),
  
  Profile: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  ),
  
  Settings: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="3" />
      <path d="M12 1v6m0 6v6M1 12h6m6 0h6" />
    </svg>
  ),
  
  Search: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="11" cy="11" r="8" />
      <path d="m21 21-4.35-4.35" />
    </svg>
  ),
  
  Analytics: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="18" y1="20" x2="18" y2="10" />
      <line x1="12" y1="20" x2="12" y2="4" />
      <line x1="6" y1="20" x2="6" y2="14" />
    </svg>
  ),
  
  Plus: () => (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  ),
};

/**
 * Example usage:
 * 
 * const tabs: TabItem[] = [
 *   {
 *     id: 'home',
 *     label: 'Home',
 *     icon: <TabIcons.Home />,
 *     path: '/dashboard',
 *   },
 *   {
 *     id: 'documents',
 *     label: 'Documents',
 *     icon: <TabIcons.Documents />,
 *     path: '/documents',
 *   },
 *   {
 *     id: 'notifications',
 *     label: 'Alerts',
 *     icon: <TabIcons.Notifications />,
 *     path: '/notifications',
 *     badge: 5,
 *     badgeColor: 'danger',
 *   },
 *   {
 *     id: 'profile',
 *     label: 'Profile',
 *     icon: <TabIcons.Profile />,
 *     path: '/profile',
 *   },
 *   {
 *     id: 'settings',
 *     label: 'Settings',
 *     icon: <TabIcons.Settings />,
 *     path: '/settings',
 *   },
 * ];
 * 
 * <BottomTabBar tabs={tabs} />
 */

export default BottomTabBar;
