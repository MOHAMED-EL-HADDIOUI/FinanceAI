import React, { useEffect, useRef } from 'react';
import { UserPresence } from '../../hooks/usePresence';

interface LiveCursorsProps {
  presences: UserPresence[];
  containerRef?: React.RefObject<HTMLElement>;
}

export const LiveCursors: React.FC<LiveCursorsProps> = ({
  presences,
  containerRef,
}) => {
  const cursorsRef = useRef<Map<string, HTMLDivElement>>(new Map());

  useEffect(() => {
    // Update cursor positions
    presences.forEach(presence => {
      if (!presence.cursor) return;

      let cursorEl = cursorsRef.current.get(presence.userId);
      
      if (!cursorEl) {
        cursorEl = document.createElement('div');
        cursorEl.className = 'live-cursor';
        cursorEl.style.position = 'fixed';
        cursorEl.style.pointerEvents = 'none';
        cursorEl.style.zIndex = '9999';
        cursorEl.style.transition = 'all 0.15s ease-out';
        
        const target = containerRef?.current || document.body;
        target.appendChild(cursorEl);
        cursorsRef.current.set(presence.userId, cursorEl);
      }

      // Update position
      cursorEl.style.left = `${presence.cursor.x}px`;
      cursorEl.style.top = `${presence.cursor.y}px`;
      
      // Update content
      cursorEl.innerHTML = `
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          style="filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));"
        >
          <path
            d="M5.65376 12.3673L11.6538 19.3673C11.8151 19.5591 12.0696 19.6615 12.3268 19.6378C12.5839 19.6141 12.8145 19.4678 12.9421 19.2439L20.9421 5.24387C21.0694 5.02117 21.0789 4.75127 20.9678 4.52027C20.8568 4.28927 20.6388 4.12211 20.3789 4.07037L4.37888 0.570374C4.11919 0.518519 3.84991 0.598835 3.66376 0.785374C3.47761 0.971913 3.39729 1.24119 3.44915 1.50087L6.94915 17.5009C7.00089 17.7608 7.16805 17.9788 7.39905 18.0898C7.63005 18.2008 7.89995 18.1913 8.12265 18.064L5.65376 12.3673Z"
            fill="${presence.color}"
          />
        </svg>
      `;
      
      // Add label
      const label = document.createElement('div');
      label.className = 'live-cursor-label';
      label.style.cssText = `
        position: absolute;
        left: 24px;
        top: 0;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 500;
        color: white;
        white-space: nowrap;
        background-color: ${presence.color};
      `;
      label.textContent = presence.name || presence.email || presence.userId;
      cursorEl.appendChild(label);
    });

    // Clean up cursors for users no longer present
    const currentUserIds = new Set(presences.map(p => p.userId));
    cursorsRef.current.forEach((cursorEl, userId) => {
      if (!currentUserIds.has(userId)) {
        cursorEl.remove();
        cursorsRef.current.delete(userId);
      }
    });
  }, [presences, containerRef]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cursorsRef.current.forEach(cursorEl => cursorEl.remove());
      cursorsRef.current.clear();
    };
  }, []);

  return null;
};

interface SelectionOverlayProps {
  presences: UserPresence[];
  editorRef?: React.RefObject<HTMLElement>;
}

export const SelectionOverlay: React.FC<SelectionOverlayProps> = ({
  presences,
  editorRef,
}) => {
  const selectionsRef = useRef<Map<string, HTMLDivElement>>(new Map());

  useEffect(() => {
    if (!editorRef?.current) return;

    const editor = editorRef.current;
    const editorRect = editor.getBoundingClientRect();

    presences.forEach(presence => {
      if (!presence.selection || !presence.selection.start || !presence.selection.end) {
        // Remove selection if it exists
        const selectionEl = selectionsRef.current.get(presence.userId);
        if (selectionEl) {
          selectionEl.remove();
          selectionsRef.current.delete(presence.userId);
        }
        return;
      }

      let selectionEl = selectionsRef.current.get(presence.userId);
      
      if (!selectionEl) {
        selectionEl = document.createElement('div');
        selectionEl.className = 'live-selection';
        selectionEl.style.position = 'absolute';
        selectionEl.style.pointerEvents = 'none';
        selectionEl.style.opacity = '0.2';
        selectionEl.style.transition = 'all 0.15s ease-out';
        editor.appendChild(selectionEl);
        selectionsRef.current.set(presence.userId, selectionEl);
      }

      // Calculate selection bounds (simplified - would need actual text range calculation)
      const { start, end } = presence.selection;
      if (typeof start === 'number' || typeof end === 'number') {
        return;
      }
      const startX = start.x - editorRect.left;
      const startY = start.y - editorRect.top;
      const endX = end.x - editorRect.left;
      const endY = end.y - editorRect.top;

      // Update position and size
      selectionEl.style.left = `${Math.min(startX, endX)}px`;
      selectionEl.style.top = `${Math.min(startY, endY)}px`;
      selectionEl.style.width = `${Math.abs(endX - startX)}px`;
      selectionEl.style.height = `${Math.abs(endY - startY)}px`;
      selectionEl.style.backgroundColor = presence.color;
    });

    // Clean up selections for users no longer present
    const currentUserIds = new Set(presences.map(p => p.userId));
    selectionsRef.current.forEach((selectionEl, userId) => {
      if (!currentUserIds.has(userId)) {
        selectionEl.remove();
        selectionsRef.current.delete(userId);
      }
    });
  }, [presences, editorRef]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      selectionsRef.current.forEach(selectionEl => selectionEl.remove());
      selectionsRef.current.clear();
    };
  }, []);

  return null;
};

interface CursorPositionProps {
  userId: string;
  name: string;
  email: string;
  color: string;
  x: number;
  y: number;
}

export const CursorPosition: React.FC<CursorPositionProps> = ({
  userId,
  name,
  email,
  color,
  x,
  y,
}) => {
  return (
    <div
      className="live-cursor-static"
      style={{
        position: 'absolute',
        left: x,
        top: y,
        pointerEvents: 'none',
        zIndex: 9999,
      }}
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.3))' }}
      >
        <path
          d="M5.65376 12.3673L11.6538 19.3673C11.8151 19.5591 12.0696 19.6615 12.3268 19.6378C12.5839 19.6141 12.8145 19.4678 12.9421 19.2439L20.9421 5.24387C21.0694 5.02117 21.0789 4.75127 20.9678 4.52027C20.8568 4.28927 20.6388 4.12211 20.3789 4.07037L4.37888 0.570374C4.11919 0.518519 3.84991 0.598835 3.66376 0.785374C3.47761 0.971913 3.39729 1.24119 3.44915 1.50087L6.94915 17.5009C7.00089 17.7608 7.16805 17.9788 7.39905 18.0898C7.63005 18.2008 7.89995 18.1913 8.12265 18.064L5.65376 12.3673Z"
          fill={color}
        />
      </svg>
      <div
        className="px-2 py-1 rounded text-xs font-medium text-white whitespace-nowrap mt-1 ml-5"
        style={{ backgroundColor: color }}
      >
        {name || email}
      </div>
    </div>
  );
};
