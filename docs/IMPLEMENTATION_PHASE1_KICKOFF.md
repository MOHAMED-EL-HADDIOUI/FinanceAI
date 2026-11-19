# Phase 1 Implementation - Kickoff Document

## 🚀 Sprint 1-6 (Weeks 1-12)

### Immediate Actions (Week 1)

#### 1. Project Structure Setup
- [x] Create roadmap documentation
- [ ] Set up feature branches
- [ ] Configure new infrastructure components
- [ ] Update environment variables

#### 2. Database Schema Extensions
- [ ] Analytics tables (metrics, dashboards, widgets)
- [ ] Document processing (jobs, ocr_results, tables)
- [ ] Export history tracking
- [ ] User preferences (theme, language, settings)

#### 3. API Structure Expansion
```
backend/app/
├── analytics/          # NEW: Analytics & reporting
│   ├── models.py
│   ├── service.py
│   ├── queries.py
│   └── exports.py
├── processing/         # NEW: Document processing pipeline
│   ├── workers/
│   ├── ocr_service.py
│   ├── table_extractor.py
│   └── batch_processor.py
├── exports/            # NEW: PDF/Excel export
│   ├── pdf_generator.py
│   ├── excel_generator.py
│   └── templates/
└── features/           # NEW: Quick wins
    ├── voice_input.py
    ├── suggestions.py
    └── reading_time.py
```

---

## Week 1-2: Quick Wins Implementation 🎯

### 1. Export Conversations to PDF ✅
**Priority**: IMMEDIATE
**Effort**: 1 week

#### Backend
```python
# backend/app/exports/pdf_generator.py
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

class ConversationPDFExporter:
    def generate(self, conversation, messages, user):
        # PDF with logo, metadata, messages
        pass
```

#### Frontend
```typescript
// frontend/src/services/export.ts
export async function exportConversationToPDF(conversationId: string) {
  const response = await fetch(`/api/chat/conversations/${conversationId}/export/pdf`)
  const blob = await response.blob()
  downloadFile(blob, `conversation-${conversationId}.pdf`)
}
```

**API Endpoint**: `POST /api/chat/conversations/{id}/export/pdf`

---

### 2. Dark Mode 🌙
**Priority**: HIGH
**Effort**: 3 days

#### Implementation
```typescript
// frontend/src/hooks/useTheme.ts
export function useTheme() {
  const [theme, setTheme] = useState<'light' | 'dark'>('light')
  
  useEffect(() => {
    const saved = localStorage.getItem('theme')
    if (saved) setTheme(saved as 'light' | 'dark')
  }, [])
  
  const toggleTheme = () => {
    const newTheme = theme === 'light' ? 'dark' : 'light'
    setTheme(newTheme)
    localStorage.setItem('theme', newTheme)
    document.documentElement.classList.toggle('dark')
  }
  
  return { theme, toggleTheme }
}
```

**Tailwind Config Update**:
```js
// tailwind.config.js
module.exports = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        dark: {
          bg: '#1a1a1a',
          surface: '#2d2d2d',
          border: '#404040',
        }
      }
    }
  }
}
```

---

### 3. Voice Input 🎤
**Priority**: HIGH
**Effort**: 1 week

#### Frontend Component
```typescript
// frontend/src/components/VoiceInput.tsx
import { useState, useEffect } from 'react'

export function VoiceInput({ onTranscript, language }: Props) {
  const [isListening, setIsListening] = useState(false)
  const [recognition, setRecognition] = useState<SpeechRecognition | null>(null)
  
  useEffect(() => {
    if ('webkitSpeechRecognition' in window) {
      const recognition = new webkitSpeechRecognition()
      recognition.continuous = false
      recognition.lang = language === 'ar' ? 'ar-MA' : 'fr-FR'
      recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript
        onTranscript(transcript)
      }
      setRecognition(recognition)
    }
  }, [language])
  
  const toggleListening = () => {
    if (isListening) {
      recognition?.stop()
    } else {
      recognition?.start()
    }
    setIsListening(!isListening)
  }
  
  return (
    <button onClick={toggleListening}>
      {isListening ? <MicIcon className="animate-pulse" /> : <MicIcon />}
    </button>
  )
}
```

**Fallback**: Server-side STT using Whisper API for unsupported browsers

---

### 4. Suggested Questions 💡
**Priority**: MEDIUM
**Effort**: 2 days

#### Backend Logic
```python
# backend/app/features/suggestions.py
SUGGESTED_QUESTIONS = {
    "fr": [
        "Quelles sont les étapes de l'exécution budgétaire ?",
        "Comment fonctionne la Trésorerie Générale ?",
        "Quels sont les seuils des marchés publics ?",
    ],
    "ar": [
        "ما هي مراحل تنفيذ الميزانية؟",
        "كيف تعمل الخزينة العامة؟",
    ],
    "en": [
        "What are the budget execution steps?",
        "How does public procurement work?",
    ]
}

def get_dynamic_suggestions(user_history, language):
    # Based on user's recent topics
    # Using clustering or simple frequency analysis
    pass
```

#### Frontend
```typescript
// Display 3-5 suggested questions on empty conversation
<div className="suggestions">
  {suggestions.map(q => (
    <button onClick={() => handleQuestion(q)}>
      {q}
    </button>
  ))}
</div>
```

---

### 5. Reading Time Estimates ⏱️
**Priority**: LOW
**Effort**: 1 day

```python
# backend/app/features/reading_time.py
def estimate_reading_time(text: str, language: str) -> int:
    """Returns reading time in minutes"""
    words = len(text.split())
    wpm = {
        'fr': 200,
        'ar': 180,  # Arabic typically slower
        'en': 230,
    }
    return max(1, words // wpm.get(language, 200))
```

Display: "📖 5 min read" on document cards

---

## Week 3-6: Analytics Foundation 📊

### Database Schema

```sql
-- migrations/versions/xxx_add_analytics.py

CREATE TABLE analytics_metrics (
    id UUID PRIMARY KEY,
    metric_name VARCHAR NOT NULL,
    metric_type VARCHAR NOT NULL, -- counter, gauge, histogram
    value DECIMAL,
    dimensions JSONB,  -- {category, language, user_role}
    timestamp TIMESTAMP DEFAULT NOW()
);

CREATE TABLE analytics_dashboards (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    title VARCHAR NOT NULL,
    layout JSONB,  -- Widget positions and sizes
    is_default BOOLEAN DEFAULT FALSE,
    role VARCHAR,  -- Role-specific dashboards
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE analytics_widgets (
    id UUID PRIMARY KEY,
    dashboard_id UUID REFERENCES analytics_dashboards(id),
    widget_type VARCHAR NOT NULL,  -- chart, table, kpi, trend
    config JSONB NOT NULL,
    position JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE document_analytics (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    view_count INTEGER DEFAULT 0,
    query_count INTEGER DEFAULT 0,
    citation_count INTEGER DEFAULT 0,
    avg_relevance DECIMAL,
    last_accessed TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE export_history (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    export_type VARCHAR NOT NULL,  -- pdf, excel, csv
    resource_type VARCHAR,  -- conversation, report, dashboard
    resource_id UUID,
    file_size INTEGER,
    status VARCHAR DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Core Analytics Service

```python
# backend/app/analytics/service.py
from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import func
from app.models import Document, Message, Chunk

class AnalyticsService:
    
    def get_document_stats(self, days: int = 30) -> Dict[str, Any]:
        """Document upload trends"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        return {
            "total_documents": db.query(Document).count(),
            "recent_uploads": db.query(Document).filter(
                Document.created_at >= cutoff
            ).count(),
            "by_category": db.query(
                Document.category, 
                func.count(Document.id)
            ).group_by(Document.category).all(),
            "by_language": db.query(
                Document.language,
                func.count(Document.id)
            ).group_by(Document.language).all(),
        }
    
    def get_query_analytics(self, days: int = 30) -> Dict[str, Any]:
        """User query patterns"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        return {
            "total_queries": db.query(Message).filter(
                Message.role == "user",
                Message.created_at >= cutoff
            ).count(),
            "avg_confidence": db.query(
                func.avg(Message.confidence)
            ).filter(
                Message.role == "assistant",
                Message.created_at >= cutoff
            ).scalar(),
            "abstention_rate": db.query(
                func.count(Message.id)
            ).filter(
                Message.abstained == True,
                Message.created_at >= cutoff
            ).scalar() / max(1, total_queries) * 100,
        }
    
    def get_budget_variance_analysis(self, category: str) -> Dict[str, Any]:
        """Extract and analyze budget data from documents"""
        # This requires structured data extraction
        # For now, return placeholder structure
        return {
            "category": category,
            "planned": 0,
            "actual": 0,
            "variance": 0,
            "variance_pct": 0,
            "trend": "stable"  # up, down, stable
        }
    
    def get_trending_topics(self, days: int = 7) -> List[Dict[str, Any]]:
        """Identify trending topics from queries"""
        # Simple keyword extraction from recent queries
        # Future: Use NLP for better topic modeling
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        messages = db.query(Message.content).filter(
            Message.role == "user",
            Message.created_at >= cutoff
        ).all()
        
        # Keyword frequency analysis
        keywords = {}
        for msg in messages:
            words = msg.content.lower().split()
            for word in words:
                if len(word) > 4:  # Filter short words
                    keywords[word] = keywords.get(word, 0) + 1
        
        return [
            {"keyword": k, "count": v}
            for k, v in sorted(keywords.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
```

### Analytics API Endpoints

```python
# backend/app/api/routers/analytics.py
from fastapi import APIRouter, Depends
from app.core.deps import get_current_user, require_role
from app.analytics.service import AnalyticsService

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/overview")
async def get_overview(
    days: int = 30,
    user = Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    service = AnalyticsService()
    return {
        "documents": service.get_document_stats(days),
        "queries": service.get_query_analytics(days),
        "trending": service.get_trending_topics(7),
    }

@router.get("/documents/trends")
async def get_document_trends(
    days: int = 90,
    user = Depends(require_role(["ADMIN", "DOCUMENT_MANAGER"]))
):
    # Time-series data for charts
    pass

@router.get("/budget/variance")
async def get_budget_variance(
    category: str = None,
    user = Depends(require_role(["ADMIN"]))
):
    service = AnalyticsService()
    return service.get_budget_variance_analysis(category)

@router.post("/export/dashboard")
async def export_dashboard(
    dashboard_id: str,
    format: str = "pdf",  # pdf, excel
    user = Depends(get_current_user)
):
    # Generate dashboard export
    pass
```

---

## Week 7-12: Document Processing Pipeline 🏗️

### Architecture

```
Upload → Queue → OCR Worker → Table Extractor → Auto-Categorizer → Embedder → Ready
```

### Task Queue Setup

```python
# backend/app/processing/queue.py
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "financeai_processing",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)
```

### OCR Worker

```python
# backend/app/processing/workers/ocr_worker.py
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

@celery_app.task(name="process_document_ocr")
def process_ocr(document_id: str):
    doc = db.query(Document).get(document_id)
    
    # Convert PDF to images
    images = convert_from_path(doc.file_path)
    
    extracted_text = []
    for page_num, image in enumerate(images, 1):
        # Detect language
        lang = 'ara' if doc.language == 'ar' else 'fra'
        
        # OCR with confidence scores
        text = pytesseract.image_to_string(
            image,
            lang=lang,
            config='--psm 6'  # Assume uniform block of text
        )
        
        extracted_text.append({
            "page": page_num,
            "text": text,
            "confidence": calculate_confidence(text)
        })
    
    # Store results
    doc.content = "\n\n".join([p["text"] for p in extracted_text])
    doc.processing_status = "ocr_complete"
    db.commit()
    
    # Trigger next step: table extraction
    extract_tables.delay(document_id)
```

### Table Extraction

```python
# backend/app/processing/workers/table_extractor.py
import tabula

@celery_app.task(name="extract_tables")
def extract_tables(document_id: str):
    doc = db.query(Document).get(document_id)
    
    # Extract tables from PDF
    tables = tabula.read_pdf(
        doc.file_path,
        pages='all',
        multiple_tables=True
    )
    
    extracted_tables = []
    for idx, table in enumerate(tables):
        # Store as JSON
        extracted_tables.append({
            "table_id": f"{document_id}_table_{idx}",
            "data": table.to_dict('records'),
            "columns": table.columns.tolist(),
            "row_count": len(table)
        })
    
    # Save to new table: document_tables
    for table_data in extracted_tables:
        db.add(DocumentTable(
            document_id=document_id,
            table_index=idx,
            data=json.dumps(table_data)
        ))
    
    db.commit()
    
    # Trigger next step: auto-categorization
    auto_categorize.delay(document_id)
```

### Auto-Categorization

```python
# backend/app/processing/workers/categorizer.py
from app.embeddings import embed

@celery_app.task(name="auto_categorize")
def auto_categorize(document_id: str):
    doc = db.query(Document).get(document_id)
    
    # Get document embedding
    doc_embedding = embed(doc.title + " " + doc.content[:1000])
    
    # Compare with category prototypes
    categories = {
        "Budget": "budget dépenses recettes crédits",
        "Marchés publics": "appel offres soumission adjudication",
        "Trésorerie": "trésorerie paiement comptable",
        # ... more categories
    }
    
    best_match = None
    best_score = 0
    
    for category, keywords in categories.items():
        cat_embedding = embed(keywords)
        score = cosine_similarity(doc_embedding, cat_embedding)
        if score > best_score:
            best_score = score
            best_match = category
    
    if best_score > 0.7:  # Confidence threshold
        doc.category = best_match
        doc.processing_status = "ready"
    else:
        doc.processing_status = "needs_review"
    
    db.commit()
```

---

## Frontend Updates

### Analytics Dashboard Component

```typescript
// frontend/src/app/analytics/page.tsx
'use client'

import { useState, useEffect } from 'react'
import { BarChart, LineChart, PieChart } from '@/components/charts'

export default function AnalyticsDashboard() {
  const [data, setData] = useState(null)
  const [timeRange, setTimeRange] = useState(30)
  
  useEffect(() => {
    fetch(`/api/analytics/overview?days=${timeRange}`)
      .then(res => res.json())
      .then(setData)
  }, [timeRange])
  
  if (!data) return <Loading />
  
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <KPICard 
        title="Total Documents" 
        value={data.documents.total_documents}
        trend="+12%"
      />
      <KPICard 
        title="Queries (30d)" 
        value={data.queries.total_queries}
        trend="+25%"
      />
      <KPICard 
        title="Avg Confidence" 
        value={`${(data.queries.avg_confidence * 100).toFixed(1)}%`}
        trend="+5%"
      />
      
      <div className="col-span-2">
        <LineChart 
          title="Document Upload Trends"
          data={data.documents.by_category}
        />
      </div>
      
      <div>
        <PieChart 
          title="Documents by Language"
          data={data.documents.by_language}
        />
      </div>
      
      <div className="col-span-3">
        <TrendingTopics topics={data.trending} />
      </div>
    </div>
  )
}
```

---

## Testing Strategy

### Unit Tests
```python
# backend/tests/test_analytics.py
def test_document_stats():
    service = AnalyticsService()
    stats = service.get_document_stats(30)
    assert "total_documents" in stats
    assert "by_category" in stats

def test_budget_variance():
    service = AnalyticsService()
    variance = service.get_budget_variance_analysis("Infrastructure")
    assert "variance_pct" in variance
```

### Integration Tests
```python
def test_pdf_export_flow():
    # Create conversation
    # Add messages
    # Export to PDF
    # Verify PDF contains messages
    pass
```

---

## Deployment Checklist

- [ ] Update requirements.txt (celery, pytesseract, tabula-py, reportlab)
- [ ] Install Tesseract OCR on server (apt-get install tesseract-ocr tesseract-ocr-ara)
- [ ] Configure Redis for Celery
- [ ] Set up Celery worker processes
- [ ] Update environment variables
- [ ] Run database migrations
- [ ] Deploy frontend changes
- [ ] Update API documentation

---

## Monitoring & Observability

### New Metrics
- `processing_queue_length`: Documents in queue
- `ocr_processing_time`: Average OCR duration
- `export_generation_time`: PDF/Excel export duration
- `analytics_query_time`: Dashboard load time

### Alerts
- Queue backup (>100 docs pending)
- OCR failure rate >10%
- Export timeout rate >5%

---

**Status**: 🟢 Ready to Begin Implementation
**Start Date**: 2026-11-14
**Target Completion**: 2027-01-31 (12 weeks)
