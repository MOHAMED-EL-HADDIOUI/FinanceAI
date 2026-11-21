'use client'

import { useState, useEffect } from 'react'

interface SuggestedQuestionsProps {
  language?: 'fr' | 'ar' | 'en' | 'es'
  locale?: 'fr' | 'ar' | 'en' | 'es'
  questions?: string[]
  onSelect: (question: string) => void
  className?: string
  maxQuestions?: number
}

const STATIC_SUGGESTIONS = {
  fr: [
    "Quelles sont les étapes de l'exécution budgétaire ?",
    "Comment fonctionne la Trésorerie Générale du Royaume ?",
    "Quels sont les seuils des marchés publics au Maroc ?",
    "Quelle est la procédure d'engagement des dépenses publiques ?",
    "Comment sont contrôlées les dépenses publiques ?",
    "Qu'est-ce que le contrôle de l'engagement ?",
    "Qui est responsable de l'ordonnancement des paiements ?",
    "Comment fonctionne le système de la comptabilité publique ?",
  ],
  ar: [
    "ما هي مراحل تنفيذ الميزانية؟",
    "كيف تعمل الخزينة العامة للمملكة؟",
    "ما هي عتبات الصفقات العمومية في المغرب؟",
    "ما هي إجراءات الالتزام بالنفقات العمومية؟",
    "كيف يتم مراقبة النفقات العمومية؟",
    "ما هو التدبير الميزانياتي؟",
  ],
  en: [
    "What are the budget execution steps?",
    "How does the General Treasury of the Kingdom work?",
    "What are the public procurement thresholds in Morocco?",
    "What is the public expenditure commitment procedure?",
    "How are public expenditures controlled?",
    "What is expenditure commitment control?",
  ],
  es: [
    "¿Cuáles son los pasos de ejecución presupuestaria?",
    "¿Cómo funciona la Tesorería General del Reino?",
    "¿Cuáles son los umbrales de contratación pública en Marruecos?",
    "¿Cuál es el procedimiento de compromiso de gasto público?",
    "¿Cómo se controlan los gastos públicos?",
  ],
}

export function SuggestedQuestions({
  language = 'fr',
  locale,
  questions: initialQuestions,
  onSelect,
  className = '',
  maxQuestions = 5,
}: SuggestedQuestionsProps) {
  const activeLang = locale || language
  const [suggestions, setSuggestions] = useState<string[]>(initialQuestions || [])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (initialQuestions && initialQuestions.length > 0) {
      setSuggestions(initialQuestions)
      return
    }
    loadSuggestions()
  }, [activeLang, initialQuestions])

  const loadSuggestions = async () => {
    setLoading(true)

    try {
      // Try to fetch dynamic suggestions from API
      const response = await fetch(`/api/suggestions?language=${language}&limit=${maxQuestions}`)
      
      if (response.ok) {
        const data = await response.json()
        setSuggestions(data.suggestions || [])
      } else {
        // Fallback to static suggestions
        useStaticSuggestions()
      }
    } catch (error) {
      // Fallback to static suggestions
      useStaticSuggestions()
    } finally {
      setLoading(false)
    }
  }

  const useStaticSuggestions = () => {
    const staticList = STATIC_SUGGESTIONS[language] || STATIC_SUGGESTIONS.fr
    // Shuffle and take maxQuestions
    const shuffled = [...staticList].sort(() => Math.random() - 0.5)
    setSuggestions(shuffled.slice(0, maxQuestions))
  }

  if (loading) {
    return (
      <div className={`suggested-questions loading ${className}`}>
        <div className="loading-spinner"></div>
        <p className="loading-text">Loading suggestions...</p>
      </div>
    )
  }

  if (suggestions.length === 0) {
    return null
  }

  return (
    <div className={`suggested-questions ${className}`}>
      <h3 className="suggestions-title">
        {language === 'fr' && '💡 Questions suggérées'}
        {language === 'ar' && '💡 أسئلة مقترحة'}
        {language === 'en' && '💡 Suggested Questions'}
        {language === 'es' && '💡 Preguntas Sugeridas'}
      </h3>

      <div className="suggestions-grid">
        {suggestions.map((question, index) => (
          <button
            key={index}
            className="suggestion-card"
            onClick={() => onSelect(question)}
            aria-label={`Ask: ${question}`}
          >
            <span className="suggestion-icon">❓</span>
            <span className="suggestion-text">{question}</span>
            <span className="suggestion-arrow">→</span>
          </button>
        ))}
      </div>

      <style jsx>{`
        .suggested-questions {
          width: 100%;
          margin: 2rem 0;
        }

        .suggested-questions.loading {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 1rem;
          padding: 2rem;
        }

        .loading-spinner {
          width: 40px;
          height: 40px;
          border: 3px solid #e2e8f0;
          border-top-color: #3b82f6;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          to { transform: rotate(360deg); }
        }

        .loading-text {
          color: #64748b;
          font-size: 0.875rem;
        }

        .suggestions-title {
          font-size: 1.125rem;
          font-weight: 600;
          color: #1e293b;
          margin-bottom: 1rem;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }

        .suggestions-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
          gap: 1rem;
        }

        .suggestion-card {
          display: flex;
          align-items: center;
          gap: 0.75rem;
          padding: 1rem;
          background: white;
          border: 2px solid #e2e8f0;
          border-radius: 0.75rem;
          text-align: left;
          cursor: pointer;
          transition: all 0.2s;
          position: relative;
          overflow: hidden;
        }

        .suggestion-card:hover {
          border-color: #3b82f6;
          background: #f8fafc;
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(59, 130, 246, 0.1);
        }

        .suggestion-card:active {
          transform: translateY(0);
        }

        .suggestion-icon {
          font-size: 1.25rem;
          flex-shrink: 0;
        }

        .suggestion-text {
          flex: 1;
          font-size: 0.9375rem;
          color: #334155;
          line-height: 1.5;
        }

        .suggestion-arrow {
          font-size: 1.25rem;
          color: #3b82f6;
          opacity: 0;
          transform: translateX(-10px);
          transition: all 0.2s;
        }

        .suggestion-card:hover .suggestion-arrow {
          opacity: 1;
          transform: translateX(0);
        }

        /* RTL support for Arabic */
        :global([dir="rtl"]) .suggestion-card {
          direction: rtl;
        }

        :global([dir="rtl"]) .suggestion-arrow {
          transform: translateX(10px);
        }

        :global([dir="rtl"]) .suggestion-card:hover .suggestion-arrow {
          transform: translateX(0) scaleX(-1);
        }

        /* Dark mode */
        :global(.dark) .suggestions-title {
          color: #e2e8f0;
        }

        :global(.dark) .suggestion-card {
          background: #1e293b;
          border-color: #334155;
        }

        :global(.dark) .suggestion-card:hover {
          background: #334155;
          border-color: #3b82f6;
        }

        :global(.dark) .suggestion-text {
          color: #cbd5e1;
        }

        :global(.dark) .loading-text {
          color: #94a3b8;
        }

        :global(.dark) .loading-spinner {
          border-color: #334155;
          border-top-color: #3b82f6;
        }

        /* Mobile responsive */
        @media (max-width: 640px) {
          .suggestions-grid {
            grid-template-columns: 1fr;
          }

          .suggestion-card {
            padding: 0.875rem;
          }

          .suggestion-text {
            font-size: 0.875rem;
          }
        }
      `}</style>
    </div>
  )
}
