'use client'

import { useState, useEffect, useRef } from 'react'

interface SpeechRecognitionEvent extends Event {
  results: SpeechRecognitionResultList
  resultIndex: number
}

interface SpeechRecognitionErrorEvent extends Event {
  error: string
  message: string
}

interface SpeechRecognition extends EventTarget {
  continuous: boolean
  interimResults: boolean
  lang: string
  start: () => void
  stop: () => void
  abort: () => void
  onresult: (event: SpeechRecognitionEvent) => void
  onerror: (event: SpeechRecognitionErrorEvent) => void
  onend: () => void
  onstart: () => void
}

declare global {
  interface Window {
    SpeechRecognition: new () => SpeechRecognition
    webkitSpeechRecognition: new () => SpeechRecognition
  }
}

interface UseVoiceRecognitionProps {
  language?: 'fr' | 'ar' | 'en' | 'es'
  continuous?: boolean
  onTranscript?: (transcript: string) => void
  onError?: (error: string) => void
}

export function useVoiceRecognition({
  language = 'fr',
  continuous = false,
  onTranscript,
  onError,
}: UseVoiceRecognitionProps = {}) {
  const [isListening, setIsListening] = useState(false)
  const [isSupported, setIsSupported] = useState(false)
  const [transcript, setTranscript] = useState('')
  const [interimTranscript, setInterimTranscript] = useState('')
  const recognitionRef = useRef<SpeechRecognition | null>(null)

  // Language codes mapping
  const languageCodes: Record<string, string> = {
    fr: 'fr-FR',
    ar: 'ar-MA', // Moroccan Arabic
    en: 'en-US',
    es: 'es-ES',
  }

  useEffect(() => {
    // Check if browser supports speech recognition
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition

    if (!SpeechRecognition) {
      setIsSupported(false)
      console.warn('Speech recognition not supported in this browser')
      return
    }

    setIsSupported(true)

    // Initialize recognition
    const recognition = new SpeechRecognition()
    recognition.continuous = continuous
    recognition.interimResults = true
    recognition.lang = languageCodes[language] || 'fr-FR'

    recognition.onstart = () => {
      setIsListening(true)
      setTranscript('')
      setInterimTranscript('')
    }

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      let interim = ''
      let final = ''

      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i]
        const transcriptPart = result[0].transcript

        if (result.isFinal) {
          final += transcriptPart + ' '
        } else {
          interim += transcriptPart
        }
      }

      setInterimTranscript(interim)

      if (final) {
        const newTranscript = (transcript + final).trim()
        setTranscript(newTranscript)
        
        if (onTranscript) {
          onTranscript(newTranscript)
        }

        if (!continuous) {
          recognition.stop()
        }
      }
    }

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      console.error('Speech recognition error:', event.error)
      
      const errorMessages: Record<string, string> = {
        'no-speech': 'No speech detected. Please try again.',
        'audio-capture': 'Microphone access denied or not available.',
        'not-allowed': 'Microphone permission denied.',
        'network': 'Network error. Please check your connection.',
        'aborted': 'Speech recognition aborted.',
      }

      const message = errorMessages[event.error] || 'Speech recognition error occurred.'
      
      if (onError) {
        onError(message)
      }

      setIsListening(false)
    }

    recognition.onend = () => {
      setIsListening(false)
    }

    recognitionRef.current = recognition

    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.abort()
      }
    }
  }, [language, continuous, onTranscript, onError])

  const start = () => {
    if (recognitionRef.current && !isListening) {
      try {
        recognitionRef.current.start()
      } catch (error) {
        console.error('Failed to start speech recognition:', error)
        if (onError) {
          onError('Failed to start voice recognition')
        }
      }
    }
  }

  const stop = () => {
    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop()
    }
  }

  const toggle = () => {
    if (isListening) {
      stop()
    } else {
      start()
    }
  }

  const reset = () => {
    setTranscript('')
    setInterimTranscript('')
  }

  return {
    isSupported,
    isListening,
    transcript,
    interimTranscript,
    start,
    stop,
    toggle,
    reset,
  }
}
