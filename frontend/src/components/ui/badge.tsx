import React from 'react';

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'secondary' | 'destructive' | 'outline';
}

const VARIANT_CLASSES: Record<NonNullable<BadgeProps['variant']>, string> = {
  default: 'bg-blue-600 text-white border-transparent',
  secondary: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200 border-transparent',
  destructive: 'bg-red-600 text-white border-transparent',
  outline: 'text-gray-700 dark:text-gray-300 border-gray-300 dark:border-gray-700',
};

export const Badge: React.FC<BadgeProps> = ({
  className = '',
  variant = 'default',
  ...props
}) => (
  <div
    className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors ${VARIANT_CLASSES[variant]} ${className}`}
    {...props}
  />
);
