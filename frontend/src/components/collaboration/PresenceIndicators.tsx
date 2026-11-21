import React from 'react';
import { UserPresence } from '../../hooks/usePresence';

interface PresenceIndicatorsProps {
  presences: UserPresence[];
  maxVisible?: number;
  size?: 'sm' | 'md' | 'lg';
  showTooltip?: boolean;
}

export const PresenceIndicators: React.FC<PresenceIndicatorsProps> = ({
  presences,
  maxVisible = 5,
  size = 'md',
  showTooltip = true,
}) => {
  const sizeClasses = {
    sm: 'w-6 h-6 text-xs',
    md: 'w-8 h-8 text-sm',
    lg: 'w-10 h-10 text-base',
  };

  const activePresences = presences.filter(p => p.status === 'active');
  const visiblePresences = activePresences.slice(0, maxVisible);
  const overflowCount = activePresences.length - maxVisible;

  const getInitials = (name?: string, email?: string): string => {
    if (name) {
      const parts = name.split(' ');
      if (parts.length >= 2) {
        return (parts[0][0] + parts[1][0]).toUpperCase();
      }
      return name.slice(0, 2).toUpperCase();
    }
    if (email) {
      return email.slice(0, 2).toUpperCase();
    }
    return '??';
  };

  if (activePresences.length === 0) {
    return null;
  }

  return (
    <div className="flex items-center -space-x-2">
      {visiblePresences.map((presence) => (
        <div
          key={presence.userId}
          className={`
            ${sizeClasses[size]}
            relative inline-flex items-center justify-center
            rounded-full border-2 border-white dark:border-gray-800
            font-medium text-white
            transition-transform hover:scale-110 hover:z-10
            cursor-pointer
          `}
          style={{ backgroundColor: presence.color }}
          title={showTooltip ? (presence.name || presence.email) : undefined}
        >
          {getInitials(presence.name, presence.email)}
          
          {/* Status indicator */}
          <span
            className={`
              absolute bottom-0 right-0
              w-2 h-2 rounded-full border border-white dark:border-gray-800
              ${presence.status === 'active' ? 'bg-green-500' : 'bg-yellow-500'}
            `}
          />
        </div>
      ))}
      
      {overflowCount > 0 && (
        <div
          className={`
            ${sizeClasses[size]}
            relative inline-flex items-center justify-center
            rounded-full border-2 border-white dark:border-gray-800
            bg-gray-300 dark:bg-gray-700
            font-medium text-gray-700 dark:text-gray-300
            cursor-pointer
          `}
          title={showTooltip ? `${overflowCount} more user${overflowCount > 1 ? 's' : ''}` : undefined}
        >
          +{overflowCount}
        </div>
      )}
    </div>
  );
};

interface PresenceListProps {
  presences: UserPresence[];
  onUserClick?: (userId: string) => void;
}

export const PresenceList: React.FC<PresenceListProps> = ({
  presences,
  onUserClick,
}) => {
  const activePresences = presences.filter(p => p.status === 'active');
  const idlePresences = presences.filter(p => p.status === 'idle');

  const formatLastSeen = (timestamp: number): string => {
    const seconds = Math.floor((Date.now() - timestamp) / 1000);
    
    if (seconds < 60) return 'just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    return `${Math.floor(seconds / 86400)}d ago`;
  };

  const renderPresenceItem = (presence: UserPresence) => (
    <div
      key={presence.userId}
      className={`
        flex items-center gap-3 p-2 rounded-lg
        hover:bg-gray-50 dark:hover:bg-gray-800
        ${onUserClick ? 'cursor-pointer' : ''}
        transition-colors
      `}
      onClick={() => onUserClick?.(presence.userId)}
    >
      <div
        className="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-medium"
        style={{ backgroundColor: presence.color }}
      >
        {presence.name?.[0] || presence.email?.[0] || '?'}
      </div>
      
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
          {presence.name || presence.email}
        </p>
        <p className="text-xs text-gray-500 dark:text-gray-400">
          {presence.status === 'active' ? (
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 bg-green-500 rounded-full" />
              Active
            </span>
          ) : (
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 bg-yellow-500 rounded-full" />
              Idle {presence.lastSeen !== undefined ? formatLastSeen(presence.lastSeen) : ''}
            </span>
          )}
        </p>
      </div>
      
      {presence.currentPage && (
        <div className="text-xs text-gray-500 dark:text-gray-400 truncate max-w-[100px]">
          {presence.currentPage}
        </div>
      )}
    </div>
  );

  if (presences.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        <p>No one else is here</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {activePresences.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
            Active ({activePresences.length})
          </h3>
          <div className="space-y-1">
            {activePresences.map(renderPresenceItem)}
          </div>
        </div>
      )}
      
      {idlePresences.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
            Idle ({idlePresences.length})
          </h3>
          <div className="space-y-1">
            {idlePresences.map(renderPresenceItem)}
          </div>
        </div>
      )}
    </div>
  );
};

interface PresenceBadgeProps {
  presence: UserPresence;
  onClick?: () => void;
}

export const PresenceBadge: React.FC<PresenceBadgeProps> = ({
  presence,
  onClick,
}) => {
  return (
    <div
      className={`
        inline-flex items-center gap-2 px-3 py-1.5 rounded-full
        bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700
        shadow-sm
        ${onClick ? 'cursor-pointer hover:shadow-md' : ''}
        transition-all
      `}
      onClick={onClick}
    >
      <div
        className="w-6 h-6 rounded-full flex items-center justify-center text-white text-xs font-medium"
        style={{ backgroundColor: presence.color }}
      >
        {presence.name?.[0] || presence.email?.[0] || '?'}
      </div>
      
      <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
        {presence.name || presence.email}
      </span>
      
      <span
        className={`
          w-2 h-2 rounded-full
          ${presence.status === 'active' ? 'bg-green-500' : 'bg-yellow-500'}
        `}
      />
    </div>
  );
};
