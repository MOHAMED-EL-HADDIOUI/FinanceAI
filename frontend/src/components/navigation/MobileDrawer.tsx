/**
 * MobileDrawer Component
 * Phase 2B Week 6 - Day 2
 * 
 * Slide-out navigation drawer for mobile
 */

'use client';

import React, { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { useRouter } from 'next/navigation';
import { useIsMobile } from '../../hooks/useMediaQuery';
import './MobileDrawer.css';

export interface DrawerMenuItem {
  /**
   * Unique item identifier
   */
  id: string;

  /**
   * Menu item label
   */
  label: string;

  /**
   * Menu item sublabel (optional)
   */
  sublabel?: string;

  /**
   * Menu item icon
   */
  icon?: React.ReactNode;

  /**
   * Route path or click handler
   */
  path?: string;

  /**
   * Custom click handler
   */
  onClick?: () => void;

  /**
   * Badge count
   */
  badge?: number;

  /**
   * Badge color
   */
  badgeColor?: 'primary' | 'danger' | 'success' | 'warning';

  /**
   * Active state
   */
  active?: boolean;

  /**
   * Disabled state
   */
  disabled?: boolean;
}

export interface DrawerSection {
  /**
   * Section title
   */
  title?: string;

  /**
   * Section items
   */
  items: DrawerMenuItem[];
}

export interface MobileDrawerProps {
  /**
   * Drawer open state
   */
  isOpen: boolean;

  /**
   * Close handler
   */
  onClose: () => void;

  /**
   * Drawer position
   */
  position?: 'left' | 'right';

  /**
   * Drawer sections
   */
  sections?: DrawerSection[];

  /**
   * User profile info (optional)
   */
  profile?: {
    name: string;
    email: string;
    avatar?: string;
  };

  /**
   * Footer content
   */
  footer?: React.ReactNode;

  /**
   * Custom content (overrides sections)
   */
  children?: React.ReactNode;

  /**
   * Additional CSS class
   */
  className?: string;
}

export const MobileDrawer: React.FC<MobileDrawerProps> = ({
  isOpen,
  onClose,
  position = 'left',
  sections = [],
  profile,
  footer,
  children,
  className = '',
}) => {
  const drawerRef = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const isMobile = useIsMobile();

  // Lock body scroll when drawer is open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
      document.body.style.position = 'fixed';
      document.body.style.width = '100%';
    } else {
      document.body.style.overflow = '';
      document.body.style.position = '';
      document.body.style.width = '';
    }

    return () => {
      document.body.style.overflow = '';
      document.body.style.position = '';
      document.body.style.width = '';
    };
  }, [isOpen]);

  // Close on escape key
  useEffect(() => {
    if (!isOpen) return;

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  // Focus trap
  useEffect(() => {
    if (!isOpen || !drawerRef.current) return;

    const drawer = drawerRef.current;
    const focusableElements = drawer.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];

    const handleTab = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey) {
        if (document.activeElement === firstElement) {
          e.preventDefault();
          lastElement?.focus();
        }
      } else {
        if (document.activeElement === lastElement) {
          e.preventDefault();
          firstElement?.focus();
        }
      }
    };

    drawer.addEventListener('keydown', handleTab as any);
    firstElement?.focus();

    return () => {
      drawer.removeEventListener('keydown', handleTab as any);
    };
  }, [isOpen]);

  // Don't render on desktop or when closed
  if (!isMobile || !isOpen) {
    return null;
  }

  const handleMenuItemClick = (item: DrawerMenuItem) => {
    if (item.disabled) return;

    // Custom click handler
    if (item.onClick) {
      item.onClick();
    }

    // Navigate to path
    if (item.path) {
      router.push(item.path);
    }

    // Close drawer
    onClose();

    // Haptic feedback
    if ('vibrate' in navigator) {
      navigator.vibrate(10);
    }
  };

  const drawerContent = (
    <>
      {/* Backdrop */}
      <div className="mobile-drawer-backdrop" onClick={onClose} />

      {/* Drawer */}
      <div
        ref={drawerRef}
        className={`mobile-drawer ${position} ${className}`}
        role="dialog"
        aria-modal="true"
        aria-label="Navigation menu"
      >
        {/* Header */}
        <div className="mobile-drawer-header">
          <h2 className="mobile-drawer-title">Menu</h2>
          <button
            className="mobile-drawer-close"
            onClick={onClose}
            aria-label="Close menu"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="mobile-drawer-content">
          {/* User Profile */}
          {profile && (
            <div className="mobile-drawer-profile">
              <div className="mobile-drawer-avatar">
                {profile.avatar ? (
                  <img src={profile.avatar} alt={profile.name} />
                ) : (
                  profile.name.charAt(0).toUpperCase()
                )}
              </div>
              <div className="mobile-drawer-profile-info">
                <p className="mobile-drawer-profile-name">{profile.name}</p>
                <p className="mobile-drawer-profile-email">{profile.email}</p>
              </div>
            </div>
          )}

          {/* Custom Content */}
          {children}

          {/* Sections */}
          {!children &&
            sections.map((section, sectionIndex) => (
              <div key={sectionIndex} className="mobile-drawer-section">
                {section.title && (
                  <h3 className="mobile-drawer-section-title">
                    {section.title}
                  </h3>
                )}
                <ul className="mobile-drawer-menu">
                  {section.items.map((item) => (
                    <li key={item.id}>
                      <button
                        className={`
                          mobile-drawer-menu-item
                          ${item.active ? 'active' : ''}
                          ${item.disabled ? 'disabled' : ''}
                        `}
                        onClick={() => handleMenuItemClick(item)}
                        disabled={item.disabled}
                      >
                        {/* Icon */}
                        {item.icon && (
                          <div className="mobile-drawer-menu-icon">
                            {item.icon}
                          </div>
                        )}

                        {/* Content */}
                        <div className="mobile-drawer-menu-content">
                          <p className="mobile-drawer-menu-label">
                            {item.label}
                          </p>
                          {item.sublabel && (
                            <p className="mobile-drawer-menu-sublabel">
                              {item.sublabel}
                            </p>
                          )}
                        </div>

                        {/* Badge */}
                        {item.badge !== undefined && item.badge > 0 && (
                          <span
                            className={`mobile-drawer-menu-badge ${
                              item.badgeColor || 'primary'
                            }`}
                          >
                            {item.badge > 99 ? '99+' : item.badge}
                          </span>
                        )}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
        </div>

        {/* Footer */}
        {footer && <div className="mobile-drawer-footer">{footer}</div>}
      </div>
    </>
  );

  // Render in portal to avoid z-index issues
  return createPortal(drawerContent, document.body);
};

/**
 * Example usage:
 * 
 * const [isDrawerOpen, setIsDrawerOpen] = useState(false);
 * 
 * const sections: DrawerSection[] = [
 *   {
 *     title: 'Main',
 *     items: [
 *       {
 *         id: 'dashboard',
 *         label: 'Dashboard',
 *         icon: <HomeIcon />,
 *         path: '/dashboard',
 *         active: true,
 *       },
 *       {
 *         id: 'documents',
 *         label: 'Documents',
 *         icon: <FileIcon />,
 *         path: '/documents',
 *       },
 *     ],
 *   },
 *   {
 *     title: 'Settings',
 *     items: [
 *       {
 *         id: 'settings',
 *         label: 'Settings',
 *         icon: <SettingsIcon />,
 *         path: '/settings',
 *       },
 *       {
 *         id: 'logout',
 *         label: 'Logout',
 *         icon: <LogoutIcon />,
 *         onClick: handleLogout,
 *       },
 *     ],
 *   },
 * ];
 * 
 * <MobileDrawer
 *   isOpen={isDrawerOpen}
 *   onClose={() => setIsDrawerOpen(false)}
 *   profile={{
 *     name: 'John Doe',
 *     email: 'john@example.com',
 *     avatar: '/avatar.jpg',
 *   }}
 *   sections={sections}
 *   footer={<p>© 2025 FinanceAI</p>}
 * />
 */

export default MobileDrawer;
