import React, { useState, useEffect } from 'react';
import { usePWA } from '../../hooks/usePWA';
import './InstallPrompt.css';

interface InstallPromptProps {
  /** Auto-show delay in ms (default: 30000 = 30s) */
  autoShowDelay?: number;
  /** Show only after N visits (default: 2) */
  minVisits?: number;
  /** Cooldown period after dismiss in days (default: 7) */
  dismissCooldown?: number;
  /** Custom title */
  title?: string;
  /** Custom message */
  message?: string;
  /** Show close button */
  showClose?: boolean;
  /** Position */
  position?: 'top' | 'bottom';
  /** Callback on install */
  onInstall?: () => void;
  /** Callback on dismiss */
  onDismiss?: () => void;
}

const STORAGE_KEYS = {
  VISIT_COUNT: 'financeai_visit_count',
  LAST_DISMISS: 'financeai_install_dismiss_date',
  INSTALL_PROMPTED: 'financeai_install_prompted'
};

export function InstallPrompt({
  autoShowDelay = 30000,
  minVisits = 2,
  dismissCooldown = 7,
  title = 'Install FinanceAI',
  message = 'Get instant access to your financial documents and analytics. Works offline!',
  showClose = true,
  position = 'bottom',
  onInstall,
  onDismiss
}: InstallPromptProps) {
  const { isInstallable, isInstalled, promptInstall } = usePWA();
  const [isVisible, setIsVisible] = useState(false);
  const [isInstalling, setIsInstalling] = useState(false);
  
  // Track visits and check if prompt should be shown
  useEffect(() => {
    if (isInstalled || !isInstallable) {
      return;
    }
    
    // Increment visit count
    const visitCount = parseInt(localStorage.getItem(STORAGE_KEYS.VISIT_COUNT) || '0') + 1;
    localStorage.setItem(STORAGE_KEYS.VISIT_COUNT, visitCount.toString());
    
    // Check if minimum visits reached
    if (visitCount < minVisits) {
      console.log(`[InstallPrompt] Visit ${visitCount}/${minVisits}`);
      return;
    }
    
    // Check if already prompted this session
    const prompted = sessionStorage.getItem(STORAGE_KEYS.INSTALL_PROMPTED);
    if (prompted) {
      return;
    }
    
    // Check cooldown period after dismiss
    const lastDismiss = localStorage.getItem(STORAGE_KEYS.LAST_DISMISS);
    if (lastDismiss) {
      const daysSinceDismiss = (Date.now() - parseInt(lastDismiss)) / (1000 * 60 * 60 * 24);
      if (daysSinceDismiss < dismissCooldown) {
        console.log(`[InstallPrompt] Cooldown active: ${Math.ceil(dismissCooldown - daysSinceDismiss)} days remaining`);
        return;
      }
    }
    
    // Auto-show after delay
    const timer = setTimeout(() => {
      console.log('[InstallPrompt] Showing prompt');
      setIsVisible(true);
      sessionStorage.setItem(STORAGE_KEYS.INSTALL_PROMPTED, 'true');
    }, autoShowDelay);
    
    return () => clearTimeout(timer);
  }, [isInstallable, isInstalled, autoShowDelay, minVisits, dismissCooldown]);
  
  const handleInstall = async () => {
    setIsInstalling(true);
    
    try {
      const outcome = await promptInstall();
      
      if (outcome === 'accepted') {
        console.log('[InstallPrompt] User accepted install');
        onInstall?.();
        setIsVisible(false);
      } else if (outcome === 'dismissed') {
        console.log('[InstallPrompt] User dismissed install');
        handleDismiss();
      }
    } catch (error) {
      console.error('[InstallPrompt] Install failed:', error);
    } finally {
      setIsInstalling(false);
    }
  };
  
  const handleDismiss = () => {
    setIsVisible(false);
    localStorage.setItem(STORAGE_KEYS.LAST_DISMISS, Date.now().toString());
    onDismiss?.();
  };
  
  if (!isVisible || isInstalled) {
    return null;
  }
  
  return (
    <div 
      className={`install-prompt install-prompt--${position}`}
      role="dialog"
      aria-labelledby="install-prompt-title"
      aria-describedby="install-prompt-message"
    >
      <div className="install-prompt__content">
        <div className="install-prompt__icon">
          <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
            <rect width="48" height="48" rx="12" fill="#6366F1"/>
            <path 
              d="M24 14v16m0 0l-6-6m6 6l6-6M14 32v2a2 2 0 002 2h16a2 2 0 002-2v-2" 
              stroke="white" 
              strokeWidth="3" 
              strokeLinecap="round" 
              strokeLinejoin="round"
            />
          </svg>
        </div>
        
        <div className="install-prompt__text">
          <h3 id="install-prompt-title" className="install-prompt__title">
            {title}
          </h3>
          <p id="install-prompt-message" className="install-prompt__message">
            {message}
          </p>
        </div>
        
        <div className="install-prompt__actions">
          <button
            type="button"
            className="install-prompt__button install-prompt__button--primary"
            onClick={handleInstall}
            disabled={isInstalling}
          >
            {isInstalling ? (
              <>
                <span className="install-prompt__spinner" />
                Installing...
              </>
            ) : (
              'Install App'
            )}
          </button>
          
          {showClose && (
            <button
              type="button"
              className="install-prompt__button install-prompt__button--secondary"
              onClick={handleDismiss}
              aria-label="Dismiss install prompt"
            >
              Not Now
            </button>
          )}
        </div>
      </div>
      
      {showClose && (
        <button
          type="button"
          className="install-prompt__close"
          onClick={handleDismiss}
          aria-label="Close"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <path 
              d="M18 6L6 18M6 6l12 12" 
              stroke="currentColor" 
              strokeWidth="2" 
              strokeLinecap="round" 
              strokeLinejoin="round"
            />
          </svg>
        </button>
      )}
    </div>
  );
}

// Standalone install button component
interface InstallButtonProps {
  variant?: 'primary' | 'secondary' | 'outline';
  size?: 'sm' | 'md' | 'lg';
  fullWidth?: boolean;
  children?: React.ReactNode;
  onInstall?: () => void;
}

export function InstallButton({
  variant = 'primary',
  size = 'md',
  fullWidth = false,
  children = 'Install App',
  onInstall
}: InstallButtonProps) {
  const { isInstallable, isInstalled, promptInstall } = usePWA();
  const [isInstalling, setIsInstalling] = useState(false);
  
  if (!isInstallable || isInstalled) {
    return null;
  }
  
  const handleClick = async () => {
    setIsInstalling(true);
    
    try {
      const outcome = await promptInstall();
      
      if (outcome === 'accepted') {
        onInstall?.();
      }
    } catch (error) {
      console.error('[InstallButton] Install failed:', error);
    } finally {
      setIsInstalling(false);
    }
  };
  
  return (
    <button
      type="button"
      className={`
        install-button
        install-button--${variant}
        install-button--${size}
        ${fullWidth ? 'install-button--full-width' : ''}
      `}
      onClick={handleClick}
      disabled={isInstalling}
    >
      {isInstalling ? (
        <>
          <span className="install-button__spinner" />
          Installing...
        </>
      ) : (
        <>
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className="install-button__icon">
            <path 
              d="M10 3v10m0 0l-4-4m4 4l4-4M3 15v1a2 2 0 002 2h10a2 2 0 002-2v-1" 
              stroke="currentColor" 
              strokeWidth="2" 
              strokeLinecap="round" 
              strokeLinejoin="round"
            />
          </svg>
          {children}
        </>
      )}
    </button>
  );
}
