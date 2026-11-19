# Phase 1B: Smart Document Processing Pipeline

**Start Date:** November 14, 2026  
**Target Completion:** December 1, 2026 (2 weeks)  
**Status:** 🚀 In Progress

---

## Overview

Phase 1B transforms FinanceAI's document ingestion from a simple upload form into an enterprise-grade processing pipeline capable of handling:
- **Batch uploads** (10+ files simultaneously)
- **OCR** for scanned PDFs (Arabic + French)
- **Auto-categorization** using AI embeddings
- **Table extraction** from financial documents
- **Document versioning** with diff detection
- **Processing queue** with real-time status

---

## Features Breakdown

### 1. Batch Upload with Progress Tracking ⭐
**Priority:** HIGH | **Effort:** 3 days

**User Story:**
> As a finance professional, I want to upload multiple budget documents at once and track their processing status in real-time.

**Implementation:**
- Drag & drop zone supporting 10+ files
- Frontend upload queue with progress bars
- Backend parallel processing (Celery workers)
- WebSocket for real-time status updates
- Resume capability for failed uploads

**UI Components:**
- `BatchUploadZone.tsx` - Drag & drop area
- `UploadQueue.tsx` - Processing status list
- `UploadProgressCard.tsx` - Per-file progress

**Backend:**
- `POST /api/v1/documents/batch` - Batch upload endpoint
- Celery task: `process_document_batch`
- WebSocket endpoint: `/ws/upload-status/{upload_id}`

**Database:**
```sql
upload_batches:
  - id (UUID)
  - user_id (FK)
  - total_files (int)
  - processed_files (int)
  - failed_files (int)
  - status (enum: queued, processing, completed, failed)
  - created_at
  - completed_at

upload_batch_items:
  - id (UUID)
  - batch_id (FK)
  - filename
  - file_size
  - status (enum: pending, processing, completed, failed)
  - error_message
  - document_id (FK, nullable)
```

---

### 2. OCR for Scanned PDFs ⭐⭐
**Priority:** HIGH | **Effort:** 5 days

**User Story:**
> As an archivist, I want to upload scanned PDFs from the 1990s and have them searchable in both Arabic and French.

**Implementation:**
- Tesseract OCR (Arabic + French language packs)
- Image preprocessing (deskew, denoise, contrast enhancement)
- Quality detection (confidence scoring)
- Fallback to image-as-document if OCR confidence < 60%
- PDF/A compliance for archival

**OCR Pipeline:**
1. **Detection** - Is this a scanned PDF? (image ratio > 80%)
2. **Preprocessing** - Enhance image quality (OpenCV)
3. **OCR** - Extract text (Tesseract, language auto-detect)
4. **Quality Check** - Confidence > 60%?
5. **Post-processing** - Clean artifacts, normalize whitespace
6. **Indexing** - Normal RAG pipeline

**Backend:**
- Celery task: `ocr_document_task`
- Service: `OCRService` in `app/services/ocr_service.py`
- Quality metrics: `ocr_confidence`, `detected_language`, `preprocessing_applied`

**Dependencies:**
```txt
pytesseract==0.3.13
pdf2image==1.17.0
Pillow==11.0.0
opencv-python==4.10.0.84
```

**Configuration:**
```python
OCR_LANGUAGES = ["fra", "ara", "eng"]
OCR_CONFIDENCE_THRESHOLD = 0.6
OCR_MAX_FILE_SIZE = 50_000_000  # 50MB
OCR_PREPROCESSING_ENABLED = True
```

---

### 3. Auto-Categorization using Embeddings ⭐
**Priority:** MEDIUM | **Effort:** 4 days

**User Story:**
> As a document manager, I don't want to manually categorize 100+ budget files—the system should suggest categories automatically.

**Implementation:**
- Embedding-based classification
- Zero-shot classification for new categories
- Multi-label support (document can have 2+ categories)
- Confidence scoring per category
- Manual override capability

**Categories (Initial):**
- Budget/Finance
- Procurement/Tenders
- Regulations/Laws
- Reports/Analysis
- Contracts/Agreements
- Correspondence
- Meeting Minutes
- Strategic Plans

**Approach:**
1. Extract first 500 words of document
2. Generate embedding (using existing embedding model)
3. Compare against category embeddings (pre-computed)
4. Return top 3 categories with confidence scores
5. Auto-assign if confidence > 0.75

**Backend:**
- Service: `AutoCategorizationService`
- Celery task: `auto_categorize_document_task`
- API: `POST /api/v1/documents/{id}/suggest-categories`

**Database:**
```sql
ALTER TABLE documents ADD COLUMN auto_category VARCHAR(100);
ALTER TABLE documents ADD COLUMN category_confidence FLOAT;
ALTER TABLE documents ADD COLUMN suggested_categories JSONB;

-- Example:
suggested_categories = {
  "Budget/Finance": 0.89,
  "Reports/Analysis": 0.45,
  "Strategic Plans": 0.23
}
```

---

### 4. Financial Table Extraction ⭐⭐
**Priority:** HIGH | **Effort:** 5 days

**User Story:**
> As an analyst, I want to extract budget tables from PDFs into structured data I can query and export to Excel.

**Implementation:**
- Tabula-py for PDF table detection
- Camelot-py for complex tables
- Table structure inference (headers, data rows)
- CSV/JSON export per table
- Metadata: table position, page number, dimensions

**Detection Pipeline:**
1. **Scan** - Identify pages with tables (visual analysis)
2. **Extract** - Use Tabula + Camelot
3. **Validate** - Check structure (headers present, numeric columns)
4. **Store** - JSON in database + CSV export available
5. **Link** - Associate table with document chunk

**Backend:**
- Service: `TableExtractionService`
- Celery task: `extract_tables_task`
- API: `GET /api/v1/documents/{id}/tables`
- API: `GET /api/v1/documents/{id}/tables/{table_id}/export?format=csv|json|excel`

**Database:**
```sql
document_tables:
  - id (UUID)
  - document_id (FK)
  - page_number (int)
  - table_index (int) -- if multiple tables per page
  - data (JSONB) -- structured table data
  - headers (TEXT[])
  - row_count (int)
  - column_count (int)
  - confidence (float)
  - extraction_method (enum: tabula, camelot, manual)
  - created_at
```

**Dependencies:**
```txt
tabula-py==2.9.3
camelot-py[cv]==0.11.0
pdfplumber==0.11.4
```

---

### 5. Document Versioning & Diff Detection ⭐
**Priority:** MEDIUM | **Effort:** 4 days

**User Story:**
> As a compliance officer, I want to see what changed between Budget 2024 v1 and v2, with highlighted differences.

**Implementation:**
- Automatic version detection (filename patterns)
- Content diff using difflib
- Semantic change detection (what actually changed vs typos)
- Visual diff UI (side-by-side comparison)
- Version lineage tracking

**Patterns:**
- `budget_2024_v1.pdf` → `budget_2024_v2.pdf`
- `loi_finances_draft.pdf` → `loi_finances_final.pdf`
- `plan_strategique_2024.pdf` → `plan_strategique_2024_revised.pdf`

**Backend:**
- Service: `DocumentVersionService`
- API: `GET /api/v1/documents/{id}/versions`
- API: `GET /api/v1/documents/{id}/diff/{other_id}`
- Celery task: `detect_and_link_versions_task`

**Database:**
```sql
document_versions:
  - id (UUID)
  - document_id (FK) -- the newer version
  - previous_version_id (FK) -- the older version
  - version_number (int)
  - change_summary (TEXT)
  - diff_stats (JSONB) -- {added: 150, deleted: 30, modified: 50}
  - created_at

document_changes:
  - id (UUID)
  - version_id (FK)
  - change_type (enum: addition, deletion, modification)
  - page_number (int)
  - chunk_id (FK, nullable)
  - before_text (TEXT)
  - after_text (TEXT)
  - semantic_impact (enum: major, minor, typo)
```

---

### 6. Processing Queue Dashboard 📊
**Priority:** HIGH | **Effort:** 3 days

**User Story:**
> As an admin, I want to monitor the document processing queue, see bottlenecks, and retry failed jobs.

**Implementation:**
- Real-time queue visualization
- Worker health monitoring
- Failed job retry interface
- Processing metrics (avg time per stage)
- Alerting for stuck jobs

**UI Components:**
- `/admin/processing-queue` page
- Queue stats: Pending, Processing, Completed, Failed
- Worker list with status indicators
- Job details modal with logs
- Bulk retry functionality

**Backend:**
- API: `GET /api/v1/admin/processing-queue/stats`
- API: `GET /api/v1/admin/processing-queue/jobs?status=failed`
- API: `POST /api/v1/admin/processing-queue/jobs/{id}/retry`
- Celery monitoring via Flower or custom dashboard

---

## Technical Architecture

### Celery Task Queue
```python
# Task priorities
CELERY_TASK_ROUTES = {
    'app.tasks.ocr_document_task': {'queue': 'ocr', 'priority': 5},
    'app.tasks.extract_tables_task': {'queue': 'extraction', 'priority': 7},
    'app.tasks.auto_categorize_document_task': {'queue': 'default', 'priority': 3},
    'app.tasks.detect_versions_task': {'queue': 'default', 'priority': 2},
}

# Worker configuration
celery -A app.celery worker \
  --loglevel=info \
  --concurrency=4 \
  --queues=ocr,extraction,default
```

### Storage Optimization
- Chunked uploads (10MB chunks)
- S3/MinIO for document storage
- Database stores metadata only
- Temporary files cleaned after processing

### Error Handling
```python
@celery_app.task(bind=True, max_retries=3)
def ocr_document_task(self, document_id):
    try:
        # OCR logic
        pass
    except TemporaryError as e:
        # Retry after exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
    except PermanentError as e:
        # Mark as failed, don't retry
        mark_document_failed(document_id, str(e))
```

---

## API Endpoints (Phase 1B)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/v1/documents/batch` | Batch upload |
| GET | `/api/v1/documents/batch/{id}/status` | Batch status |
| POST | `/api/v1/documents/{id}/ocr` | Trigger OCR |
| GET | `/api/v1/documents/{id}/ocr-status` | OCR progress |
| POST | `/api/v1/documents/{id}/suggest-categories` | Auto-categorize |
| GET | `/api/v1/documents/{id}/tables` | List tables |
| GET | `/api/v1/documents/{id}/tables/{tid}/export` | Export table |
| GET | `/api/v1/documents/{id}/versions` | Version history |
| GET | `/api/v1/documents/{id}/diff/{other_id}` | Compare versions |
| GET | `/api/v1/admin/processing-queue/stats` | Queue stats |
| POST | `/api/v1/admin/processing-queue/jobs/{id}/retry` | Retry job |

---

## Database Migrations

**New Tables:**
1. `upload_batches`
2. `upload_batch_items`
3. `document_tables`
4. `document_versions`
5. `document_changes`
6. `processing_jobs` (Celery task tracking)

**Altered Tables:**
1. `documents` - Add: `auto_category`, `category_confidence`, `suggested_categories`, `has_tables`, `table_count`, `is_scanned`, `ocr_confidence`

---

## Dependencies Added

```txt
# Already installed from Phase 1A:
pytesseract==0.3.13
pdf2image==1.17.0
tabula-py==2.9.3
Pillow==11.0.0
celery[redis]==5.4.0

# New for Phase 1B:
opencv-python==4.10.0.84
camelot-py[cv]==0.11.0
pdfplumber==0.11.4
redis==5.2.0
flower==2.0.1  # Celery monitoring
websockets==13.1
python-multipart==0.0.9  # File uploads
```

---

## Implementation Timeline

### Week 1 (Nov 14-20)
**Days 1-2:** Batch Upload + Queue Infrastructure
- Backend: Batch upload endpoint, database models
- Frontend: BatchUploadZone, UploadQueue components
- Celery: Basic task queue setup

**Days 3-5:** OCR Integration
- Tesseract setup + Arabic language pack
- OCR service with preprocessing
- Quality validation + confidence scoring

### Week 2 (Nov 21-27)
**Days 6-7:** Auto-Categorization
- Embedding-based classification
- Category confidence scoring
- Suggestion API

**Days 8-9:** Table Extraction
- Tabula + Camelot integration
- Table detection pipeline
- Export functionality

**Day 10:** Document Versioning
- Version detection logic
- Diff calculation
- API endpoints

### Buffer (Nov 28-Dec 1)
- Processing queue dashboard
- Testing & bug fixes
- Documentation
- Performance optimization

---

## Success Metrics

### Technical
- [ ] Batch upload handles 20+ files simultaneously
- [ ] OCR processes 1 page/second (avg)
- [ ] Auto-categorization accuracy > 80%
- [ ] Table extraction success rate > 75%
- [ ] Version detection accuracy > 90%
- [ ] Processing queue < 5 min for standard PDFs

### User Experience
- [ ] Upload progress updates every second
- [ ] Clear error messages for all failures
- [ ] One-click retry for failed jobs
- [ ] Visual diff for document versions
- [ ] Exportable tables (CSV/Excel)

### Business
- [ ] 5x faster document onboarding
- [ ] 90% reduction in manual categorization
- [ ] Support for legacy scanned documents
- [ ] Real-time visibility into processing

---

## Risk Mitigation

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| OCR accuracy low for old scans | HIGH | MEDIUM | Preprocessing + manual fallback |
| Table extraction fails complex layouts | MEDIUM | HIGH | Multiple extraction methods |
| Celery worker crashes | HIGH | LOW | Auto-restart + monitoring |
| Storage costs escalate | MEDIUM | MEDIUM | Compression + cleanup jobs |
| Arabic OCR poor quality | HIGH | MEDIUM | Tesseract Arabic pack + validation |

---

## Next Steps

1. **Now:** Begin batch upload implementation
2. **Day 2:** Celery task queue setup
3. **Day 3:** OCR service development
4. **Day 5:** Testing OCR with real scanned PDFs
5. **Day 7:** Auto-categorization integration
6. **Day 9:** Table extraction + export
7. **Day 10:** Document versioning
8. **Day 12:** Processing queue dashboard
9. **Day 14:** Phase 1B complete, begin Phase 1C

---

**Status:** 🚀 Ready to Begin  
**Team:** 1 developer (full-stack + AI integration)  
**Expected Outcome:** Enterprise-grade document processing pipeline
