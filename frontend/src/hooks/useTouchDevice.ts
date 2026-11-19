/**
 * useTouchDevice Hook
 * Phase 2B Week 6 - Day 1
 * 
 * Detect touch capabilities and device type
 */

import { useState, useEffect, useMemo } from 'react';

interface TouchCapabilities {
  hasTouch: boolean;
  hasHover: boolean;
  hasPointer: boolean;
  maxTouchPoints: number;
  pointerType: 'touch' | 'mouse' | 'pen' | 'none';
  isTouchOnly: boolean;
}

/**
 * Detect if device has touch capabilities
 */
function detectTouchCapabilities(): TouchCapabilities {
  if (typeof window === 'undefined' || typeof navigator === 'undefined') {
    return {
      hasTouch: false,
      hasHover: true,
      hasPointer: false,
      maxTouchPoints: 0,
      pointerType: 'none',
      isTouchOnly: false,
    };
  }

  // Check touch support
  const hasTouch =
    'ontouchstart' in window ||
    navigator.maxTouchPoints > 0 ||
    // @ts-ignore - msMaxTouchPoints is IE-specific
    navigator.msMaxTouchPoints > 0;

  // Check hover support
  const hasHover = window.matchMedia('(hover: hover)').matches;

  // Check pointer support
  const hasPointer = 'PointerEvent' in window;

  // Get max touch points
  const maxTouchPoints =
    navigator.maxTouchPoints ||
    // @ts-ignore - msMaxTouchPoints is IE-specific
    navigator.msMaxTouchPoints ||
    0;

  // Detect pointer type
  let pointerType: 'touch' | 'mouse' | 'pen' | 'none' = 'none';
  if (hasTouch && !hasHover) {
    pointerType = 'touch';
  } else if (!hasTouch && hasHover) {
    pointerType = 'mouse';
  } else if (hasTouch && hasHover) {
    // Hybrid device, default to touch
    pointerType = 'touch';
  }

  // Check if touch-only device
  const isTouchOnly = hasTouch && !hasHover;

  return {
    hasTouch,
    hasHover,
    hasPointer,
    maxTouchPoints,
    pointerType,
    isTouchOnly,
  };
}

/**
 * useTouchDevice Hook
 * 
 * @returns TouchCapabilities object
 * 
 * @example
 * const { hasTouch, isTouchOnly, pointerType } = useTouchDevice();
 */
export function useTouchDevice(): TouchCapabilities {
  const [capabilities, setCapabilities] = useState<TouchCapabilities>(
    detectTouchCapabilities
  );

  useEffect(() => {
    // Update capabilities on mount
    setCapabilities(detectTouchCapabilities());

    // Listen for pointer changes (rare, but possible with hybrid devices)
    const handlePointerChange = () => {
      setCapabilities(detectTouchCapabilities());
    };

    // Re-check on visibility change (user might connect/disconnect peripherals)
    document.addEventListener('visibilitychange', handlePointerChange);

    return () => {
      document.removeEventListener('visibilitychange', handlePointerChange);
    };
  }, []);

  return capabilities;
}

/**
 * Simple touch detection hook
 * 
 * @returns boolean - true if device has touch capabilities
 */
export function useHasTouch(): boolean {
  const { hasTouch } = useTouchDevice();
  return hasTouch;
}

/**
 * Check if device is touch-only (no mouse/hover support)
 * 
 * @returns boolean - true if device is touch-only
 */
export function useIsTouchOnly(): boolean {
  const { isTouchOnly } = useTouchDevice();
  return isTouchOnly;
}

/**
 * Get device type based on capabilities
 * 
 * @returns 'mobile' | 'tablet' | 'desktop' | 'hybrid'
 */
export function useDeviceType(): 'mobile' | 'tablet' | 'desktop' | 'hybrid' {
  const { hasTouch, hasHover, maxTouchPoints } = useTouchDevice();

  return useMemo(() => {
    if (typeof window === 'undefined') {
      return 'desktop';
    }

    const width = window.innerWidth;

    // Mobile: touch-only, small screen
    if (hasTouch && !hasHover && width < 768) {
      return 'mobile';
    }

    // Tablet: touch-only or hybrid, medium screen
    if (hasTouch && width >= 768 && width < 1024) {
      return 'tablet';
    }

    // Hybrid: touch + hover (e.g., Surface, touchscreen laptops)
    if (hasTouch && hasHover && maxTouchPoints > 0) {
      return 'hybrid';
    }

    // Desktop: no touch or hover-only
    return 'desktop';
  }, [hasTouch, hasHover, maxTouchPoints]);
}

/**
 * Check if running on iOS
 */
export function useIsIOS(): boolean {
  const [isIOS, setIsIOS] = useState(false);

  useEffect(() => {
    if (typeof navigator === 'undefined') return;

    const iosPattern = /iPad|iPhone|iPod/;
    const isSafari = /Safari/.test(navigator.userAgent) && !/Chrome/.test(navigator.userAgent);
    const isIOSDevice = iosPattern.test(navigator.userAgent) || 
      (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); // iPadOS detection

    setIsIOS(isIOSDevice);
  }, []);

  return isIOS;
}

/**
 * Check if running on Android
 */
export function useIsAndroid(): boolean {
  const [isAndroid, setIsAndroid] = useState(false);

  useEffect(() => {
    if (typeof navigator === 'undefined') return;

    const androidPattern = /Android/;
    setIsAndroid(androidPattern.test(navigator.userAgent));
  }, []);

  return isAndroid;
}

/**
 * Check if running in standalone PWA mode
 */
export function useIsStandalone(): boolean {
  const [isStandalone, setIsStandalone] = useState(false);

  useEffect(() => {
    if (typeof window === 'undefined') return;

    // iOS standalone mode
    const iosStandalone = (window.navigator as any).standalone === true;

    // Android/Chrome standalone mode
    const chromeStandalone = window.matchMedia('(display-mode: standalone)').matches;

    setIsStandalone(iosStandalone || chromeStandalone);
  }, []);

  return isStandalone;
}

/**
 * Get device pixel ratio (for retina detection)
 */
export function useDevicePixelRatio(): number {
  const [dpr, setDpr] = useState(
    typeof window !== 'undefined' ? window.devicePixelRatio : 1
  );

  useEffect(() => {
    if (typeof window === 'undefined') return;

    const handleChange = () => {
      setDpr(window.devicePixelRatio);
    };

    // Listen for DPR changes (rare, but possible when connecting to external displays)
    window.matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`).addEventListener('change', handleChange);

    return () => {
      window.matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`).removeEventListener('change', handleChange);
    };
  }, []);

  return dpr;
}

/**
 * Check if device is retina (2x or higher DPR)
 */
export function useIsRetina(): boolean {
  const dpr = useDevicePixelRatio();
  return dpr >= 2;
}

/**
 * Get network connection info
 */
export function useNetworkInfo() {
  const [networkInfo, setNetworkInfo] = useState<{
    effectiveType: '4g' | '3g' | '2g' | 'slow-2g' | 'unknown';
    downlink: number;
    rtt: number;
    saveData: boolean;
  }>({
    effectiveType: 'unknown',
    downlink: 0,
    rtt: 0,
    saveData: false,
  });

  useEffect(() => {
    if (typeof navigator === 'undefined' || !('connection' in navigator)) {
      return;
    }

    const connection = (navigator as any).connection || (navigator as any).mozConnection || (navigator as any).webkitConnection;

    if (!connection) return;

    const updateNetworkInfo = () => {
      setNetworkInfo({
        effectiveType: connection.effectiveType || 'unknown',
        downlink: connection.downlink || 0,
        rtt: connection.rtt || 0,
        saveData: connection.saveData || false,
      });
    };

    updateNetworkInfo();

    connection.addEventListener('change', updateNetworkInfo);

    return () => {
      connection.removeEventListener('change', updateNetworkInfo);
    };
  }, []);

  return networkInfo;
}

/**
 * Check if device prefers reduced data usage
 */
export function usePrefersReducedData(): boolean {
  const { saveData } = useNetworkInfo();
  return saveData;
}

/**
 * Comprehensive device detection hook
 */
export function useDevice() {
  const touchCapabilities = useTouchDevice();
  const deviceType = useDeviceType();
  const isIOS = useIsIOS();
  const isAndroid = useIsAndroid();
  const isStandalone = useIsStandalone();
  const isRetina = useIsRetina();
  const networkInfo = useNetworkInfo();

  return useMemo(
    () => ({
      ...touchCapabilities,
      deviceType,
      isIOS,
      isAndroid,
      isStandalone,
      isRetina,
      isMobile: deviceType === 'mobile',
      isTablet: deviceType === 'tablet',
      isDesktop: deviceType === 'desktop',
      isHybrid: deviceType === 'hybrid',
      network: networkInfo,
    }),
    [touchCapabilities, deviceType, isIOS, isAndroid, isStandalone, isRetina, networkInfo]
  );
}

export default useTouchDevice;
