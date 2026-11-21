'use client'

import { useVoiceRecognition } from '@/hooks/useVoiceRecognition'
import { useState } from 'react'

interface VoiceInputProps {
  language?: 'fr' | 'ar' | 'en' | 'es' | 'fr-FR' | 'ar-MA' | 'en-US' | 'es-ES'
  onTranscript: (text: string) => void
  className?: string
  disabled?: boolean
}

export function VoiceInput({ language = 'fr', onTranscript, className = '', disabled = false }: VoiceInputProps) {
  const [error, setError] = useState<string>('')
  const baseLanguage = (language.split('-')[0] as 'fr' | 'ar' | 'en' | 'es') || 'fr'

  const {
    isSupported,
    isListening,
    transcript,
    interimTranscript,
    toggle,
    reset,
  } = useVoiceRecognition({
    language: baseLanguage,
    continuous: false,
    onTranscript: (text) => {
      onTranscript(text)
      setTimeout(() => reset(), 500) // Clear after sending
    },
    onError: (err) => setError(err),
  })

  if (!isSupported || disabled) {
    return (
      <div className={`voice-input-unsupported ${className}`}>
        <button disabled className="voice-button" title="Voice input not supported in this browser">
          <MicrophoneOffIcon />
        </button>
      </div>
    )
  }

  return (
    <div className={`voice-input ${className}`}>
      <button
        onClick={toggle}
        className={`voice-button ${isListening ? 'listening' : ''}`}
        title={isListening ? 'Stop recording' : 'Start voice input'}
        aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
      >
        {isListening ? (
          <MicrophoneActiveIcon />
        ) : (
          <MicrophoneIcon />
        )}
      </button>

      {isListening && (
        <div className="voice-indicator">
          <div className="pulse-ring"></div>
          <span className="voice-text">Listening...</span>
        </div>
      )}

      {interimTranscript && (
        <div className="interim-transcript">
          <span className="interim-label">Recognizing:</span>
          <span className="interim-text">{interimTranscript}</span>
        </div>
      )}

      {error && (
        <div className="voice-error">
          <span className="error-icon">⚠️</span>
          <span className="error-text">{error}</span>
          <button onClick={() => setError('')} className="error-close">×</button>
        </div>
      )}

      <style jsx>{`
        .voice-input {
          position: relative;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }

        .voice-button {
          width: 40px;
          height: 40px;
          border-radius: 50%;
          border: 2px solid #cbd5e1;
          background: white;
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.2s;
          padding: 0;
        }

        .voice-button:hover:not(:disabled) {
          background: #f1f5f9;
          border-color: #94a3b8;
        }

        .voice-button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .voice-button.listening {
          background: #ef4444;
          border-color: #dc2626;
          animation: pulse 1.5s ease-in-out infinite;
        }

        @keyframes pulse {
          0%, 100% {
            box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7);
          }
          50% {
            box-shadow: 0 0 0 8px rgba(239, 68, 68, 0);
          }
        }

        .voice-indicator {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          position: relative;
        }

        .pulse-ring {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #ef4444;
          animation: pulse-ring 1.5s ease-out infinite;
        }

        @keyframes pulse-ring {
          0% {
            transform: scale(1);
            opacity: 1;
          }
          100% {
            transform: scale(2);
            opacity: 0;
          }
        }

        .voice-text {
          font-size: 0.875rem;
          color: #ef4444;
          font-weight: 500;
        }

        .interim-transcript {
          position: absolute;
          top: 100%;
          left: 0;
          margin-top: 0.5rem;
          padding: 0.75rem;
          background: #f8fafc;
          border: 1px solid #e2e8f0;
          border-radius: 0.5rem;
          min-width: 200px;
          max-width: 400px;
          box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
          z-index: 10;
        }

        .interim-label {
          display: block;
          font-size: 0.75rem;
          color: #64748b;
          margin-bottom: 0.25rem;
        }

        .interim-text {
          display: block;
          font-size: 0.875rem;
          color: #1e293b;
          font-style: italic;
        }

        .voice-error {
          position: absolute;
          top: 100%;
          left: 0;
          margin-top: 0.5rem;
          padding: 0.75rem;
          background: #fef2f2;
          border: 1px solid #fecaca;
          border-radius: 0.5rem;
          display: flex;
          align-items: center;
          gap: 0.5rem;
          min-width: 250px;
          box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
          z-index: 10;
        }

        .error-text {
          flex: 1;
          font-size: 0.875rem;
          color: #991b1b;
        }

        .error-close {
          background: none;
          border: none;
          color: #991b1b;
          cursor: pointer;
          font-size: 1.25rem;
          padding: 0;
          width: 20px;
          height: 20px;
        }

        /* Dark mode */
        :global(.dark) .voice-button {
          background: #1e293b;
          border-color: #475569;
          color: #e2e8f0;
        }

        :global(.dark) .voice-button:hover:not(:disabled) {
          background: #334155;
          border-color: #64748b;
        }

        :global(.dark) .interim-transcript {
          background: #1e293b;
          border-color: #334155;
        }

        :global(.dark) .interim-text {
          color: #e2e8f0;
        }
      `}</style>
    </div>
  )
}

function MicrophoneIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
      <path
        d="M10 1C8.34315 1 7 2.34315 7 4V10C7 11.6569 8.34315 13 10 13C11.6569 13 13 11.6569 13 10V4C13 2.34315 11.6569 1 10 1Z"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M16 10C16 13.3137 13.3137 16 10 16M10 16C6.68629 16 4 13.3137 4 10M10 16V19M10 19H7M10 19H13"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function MicrophoneActiveIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="white">
      <path
        d="M10 1C8.34315 1 7 2.34315 7 4V10C7 11.6569 8.34315 13 10 13C11.6569 13 13 11.6569 13 10V4C13 2.34315 11.6569 1 10 1Z"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M16 10C16 13.3137 13.3137 16 10 16M10 16C6.68629 16 4 13.3137 4 10M10 16V19M10 19H7M10 19H13"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function MicrophoneOffIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
      <path
        d="M1 1L19 19M13 10V4C13 2.34315 11.6569 1 10 1C8.34315 1 7 2.34315 7 4V10M16 10C16 13.3137 13.3137 16 10 16M10 16C6.68629 16 4 13.3137 4 10M10 16V19M10 19H7M10 19H13"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
