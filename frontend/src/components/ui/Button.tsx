/**
 * Modern Button Component
 * Supports multiple variants, sizes, states, and loading indicators
 */

import React from 'react';
import styles from './Button.module.css';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'success' | 'outline' | 'default' | 'link';
  size?: 'sm' | 'md' | 'lg' | 'xl';
  loading?: boolean;
  icon?: React.ReactNode;
  iconPosition?: 'left' | 'right';
  fullWidth?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      children,
      variant = 'primary',
      size = 'md',
      loading = false,
      icon,
      iconPosition = 'left',
      fullWidth = false,
      disabled,
      className = '',
      ...props
    },
    ref
  ) => {
    const resolvedVariant =
      variant === 'outline'
        ? 'secondary'
        : variant === 'default'
        ? 'primary'
        : variant === 'link'
        ? 'ghost'
        : variant;
    const classes = [
      styles.button,
      styles[resolvedVariant],
      styles[size],
      fullWidth && styles.fullWidth,
      loading && styles.loading,
      className,
    ]
      .filter(Boolean)
      .join(' ');

    return (
      <button
        ref={ref}
        className={classes}
        disabled={disabled || loading}
        aria-busy={loading}
        {...props}
      >
        {loading && (
          <span className={styles.spinner} aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <circle
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="3"
                strokeLinecap="round"
                className={styles.spinnerCircle}
              />
            </svg>
          </span>
        )}
        
        {!loading && icon && iconPosition === 'left' && (
          <span className={styles.icon} aria-hidden="true">
            {icon}
          </span>
        )}
        
        <span className={styles.label}>{children}</span>
        
        {!loading && icon && iconPosition === 'right' && (
          <span className={styles.icon} aria-hidden="true">
            {icon}
          </span>
        )}
      </button>
    );
  }
);

Button.displayName = 'Button';
