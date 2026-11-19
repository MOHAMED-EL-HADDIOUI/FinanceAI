import { useState, useEffect, useCallback } from 'react';

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

interface PWAState {
  isInstallable: boolean;
  isInstalled: boolean;
  isOnline: boolean;
  isUpdateAvailable: boolean;
  isStandalone: boolean;
}

interface PWAActions {
  promptInstall: () => Promise<'accepted' | 'dismissed' | null>;
  updateServiceWorker: () => Promise<void>;
  clearCache: () => Promise<void>;
  getCacheSize: () => Promise<number>;
}

interface UsePWAReturn extends PWAState, PWAActions {
  registration: ServiceWorkerRegistration | null;
}

export function usePWA(): UsePWAReturn {
  const [state, setState] = useState<PWAState>({
    isInstallable: false,
    isInstalled: false,
    isOnline: navigator.onLine,
    isUpdateAvailable: false,
    isStandalone: false
  });
  
  const [registration, setRegistration] = useState<ServiceWorkerRegistration | null>(null);
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  
  // Check if app is running in standalone mode
  useEffect(() => {
    const isStandalone = 
      window.matchMedia('(display-mode: standalone)').matches ||
      ('standalone' in navigator && (navigator as any).standalone) ||
      document.referrer.includes('android-app://');
    
    setState(prev => ({ ...prev, isStandalone }));
    
    // If already installed, update state
    if (isStandalone) {
      setState(prev => ({ ...prev, isInstalled: true }));
    }
  }, []);
  
  // Register service worker
  useEffect(() => {
    if ('serviceWorker' in navigator) {
      registerServiceWorker();
    }
  }, []);
  
  const registerServiceWorker = async () => {
    try {
      const reg = await navigator.serviceWorker.register('/service-worker.js', {
        scope: '/'
      });
      
      console.log('[PWA] Service Worker registered:', reg);
      setRegistration(reg);
      
      // Check for updates
      reg.addEventListener('updatefound', () => {
        const newWorker = reg.installing;
        
        if (newWorker) {
          newWorker.addEventListener('statechange', () => {
            if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
              console.log('[PWA] Update available');
              setState(prev => ({ ...prev, isUpdateAvailable: true }));
            }
          });
        }
      });
      
      // Check for updates on page load
      reg.update();
      
      // Check for updates every hour
      setInterval(() => {
        reg.update();
      }, 60 * 60 * 1000);
      
    } catch (error) {
      console.error('[PWA] Service Worker registration failed:', error);
    }
  };
  
  // Listen for install prompt
  useEffect(() => {
    const handleBeforeInstallPrompt = (e: Event) => {
      e.preventDefault();
      const event = e as BeforeInstallPromptEvent;
      console.log('[PWA] Install prompt available');
      
      setDeferredPrompt(event);
      setState(prev => ({ ...prev, isInstallable: true }));
    };
    
    window.addEventListener('beforeinstallprompt', handleBeforeInstallPrompt);
    
    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstallPrompt);
    };
  }, []);
  
  // Listen for app installed
  useEffect(() => {
    const handleAppInstalled = () => {
      console.log('[PWA] App installed');
      setState(prev => ({ 
        ...prev, 
        isInstalled: true, 
        isInstallable: false 
      }));
      setDeferredPrompt(null);
    };
    
    window.addEventListener('appinstalled', handleAppInstalled);
    
    return () => {
      window.removeEventListener('appinstalled', handleAppInstalled);
    };
  }, []);
  
  // Listen for online/offline
  useEffect(() => {
    const handleOnline = () => {
      console.log('[PWA] Online');
      setState(prev => ({ ...prev, isOnline: true }));
    };
    
    const handleOffline = () => {
      console.log('[PWA] Offline');
      setState(prev => ({ ...prev, isOnline: false }));
    };
    
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);
  
  // Prompt install
  const promptInstall = useCallback(async (): Promise<'accepted' | 'dismissed' | null> => {
    if (!deferredPrompt) {
      console.warn('[PWA] Install prompt not available');
      return null;
    }
    
    try {
      await deferredPrompt.prompt();
      const { outcome } = await deferredPrompt.userChoice;
      
      console.log('[PWA] Install prompt outcome:', outcome);
      
      if (outcome === 'accepted') {
        setState(prev => ({ ...prev, isInstallable: false }));
      }
      
      setDeferredPrompt(null);
      return outcome;
      
    } catch (error) {
      console.error('[PWA] Install prompt failed:', error);
      return null;
    }
  }, [deferredPrompt]);
  
  // Update service worker
  const updateServiceWorker = useCallback(async () => {
    if (!registration || !registration.waiting) {
      console.warn('[PWA] No service worker update available');
      return;
    }
    
    try {
      // Tell waiting service worker to activate
      registration.waiting.postMessage({ type: 'SKIP_WAITING' });
      
      // Reload page when new service worker activates
      navigator.serviceWorker.addEventListener('controllerchange', () => {
        console.log('[PWA] Service worker updated, reloading...');
        window.location.reload();
      });
      
      setState(prev => ({ ...prev, isUpdateAvailable: false }));
      
    } catch (error) {
      console.error('[PWA] Service worker update failed:', error);
    }
  }, [registration]);
  
  // Clear cache
  const clearCache = useCallback(async () => {
    if (!registration) {
      console.warn('[PWA] Service worker not available');
      return;
    }
    
    try {
      const messageChannel = new MessageChannel();
      
      const promise = new Promise<void>((resolve, reject) => {
        messageChannel.port1.onmessage = (event) => {
          if (event.data.success) {
            console.log('[PWA] Cache cleared');
            resolve();
          } else {
            reject(new Error('Cache clear failed'));
          }
        };
        
        setTimeout(() => reject(new Error('Timeout')), 5000);
      });
      
      registration.active?.postMessage(
        { type: 'CLEAR_CACHE' },
        [messageChannel.port2]
      );
      
      await promise;
      
    } catch (error) {
      console.error('[PWA] Cache clear failed:', error);
    }
  }, [registration]);
  
  // Get cache size
  const getCacheSize = useCallback(async (): Promise<number> => {
    if (!registration) {
      console.warn('[PWA] Service worker not available');
      return 0;
    }
    
    try {
      const messageChannel = new MessageChannel();
      
      const promise = new Promise<number>((resolve, reject) => {
        messageChannel.port1.onmessage = (event) => {
          if (event.data.size !== undefined) {
            resolve(event.data.size);
          } else {
            reject(new Error('Cache size retrieval failed'));
          }
        };
        
        setTimeout(() => reject(new Error('Timeout')), 5000);
      });
      
      registration.active?.postMessage(
        { type: 'GET_CACHE_SIZE' },
        [messageChannel.port2]
      );
      
      return await promise;
      
    } catch (error) {
      console.error('[PWA] Cache size retrieval failed:', error);
      return 0;
    }
  }, [registration]);
  
  return {
    ...state,
    registration,
    promptInstall,
    updateServiceWorker,
    clearCache,
    getCacheSize
  };
}

// Format cache size in human-readable format
export function formatCacheSize(bytes: number): string {
  if (bytes === 0) return '0 B';
  
  const units = ['B', 'KB', 'MB', 'GB'];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${units[i]}`;
}
