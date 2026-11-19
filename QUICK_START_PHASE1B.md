# Quick Start Guide: Phase 1B Smart Document Processing

**FinanceAI Premier Features**  
**Version:** 1.1.0  
**Date:** November 14, 2026

---

## 🚀 Getting Started in 5 Minutes

### Prerequisites

- Python 3.9+
- Node.js 18+
- Redis (for Celery)
- Tesseract OCR
- PostgreSQL

### 1. Install Tesseract OCR

**Ubuntu/Debian**:
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng
```

**macOS**:
```bash
brew install tesseract
```

**Windows**:
Download installer from: https://github.com/UB-Mannheim/tesseract/wiki

### 2. Install Redis

**Ubuntu/Debian**:
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

**macOS**:
```bash
brew install redis
brew services start redis
```

**Windows**:
Download from: https://redis.io/download

### 3. Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

New dependencies in Phase 1B:
- `opencv-python` - Image preprocessing for OCR
- `camelot-py[cv]` - Advanced table extraction
- `pdfplumber` - PDF table parsing
- `flower` - Celery monitoring
- `PyPDF2` - PDF manipulation

### 4. Run Database Migrations

```bash
cd backend
alembic upgrade head
```

### 5. Start Services

Open **4 terminals**:

**Terminal 1 - Backend API**:
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Celery Worker**:
```bash
cd backend
celery -A app.celery_app worker --loglevel=info -Q default,ocr,extraction
```

**Terminal 3 - Celery Flower (Optional Monitoring)**:
```bash
cd backend
celery -A app.celery_app flower
# Access at http://localhost:5555
```

**Terminal 4 - Frontend**:
```bash
cd frontend
npm run dev
# Access at http://localhost:3000
```

### 6. Access Batch Upload

Navigate to: **http://localhost:3000/documents/batch-upload**

---

## 📤 Uploading Your First Batch

### Via Web UI

1. Go to `http://localhost:3000/documents/batch-upload`
2. Click "Upload Files" tab
3. Drag & drop up to 100 files (or click to browse)
4. Supported formats: PDF, DOCX, TXT, JPG, PNG
5. Max file size: 50 MB each
6. Click "Upload" button
7. Switch to "Processing Queue" tab to watch progress

### Via API

```bash
# Upload batch
curl -X POST "http://localhost:8000/api/batch-upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "files=@document1.pdf" \
  -F "files=@document2.pdf" \
  -F "files=@document3.pdf"

# Response
{
  "batch_id": "uuid-here",
  "total_files": 3,
  "status": "pending"
}

# Check status
curl "http://localhost:8000/api/batch-upload/uuid-here/status" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Response
{
  "id": "uuid-here",
  "status": "processing",
  "total_files": 3,
  "completed_files": 1,
  "failed_files": 0,
  "progress_percentage": 33,
  "items": [
    {
      "filename": "document1.pdf",
      "status": "completed",
      "progress": 100,
      "document_id": "doc-uuid-1"
    },
    {
      "filename": "document2.pdf",
      "status": "processing",
      "progress": 60
    },
    {
      "filename": "document3.pdf",
      "status": "pending",
      "progress": 0
    }
  ]
}
```

---

## 🔍 Understanding the Processing Pipeline

### Stage 1: Upload & Validation (Instant)
- File type validation
- Size check (< 50 MB)
- Duplicate detection
- Storage in upload directory

### Stage 2: OCR Processing (~30s)
- **For scanned PDFs/images only**
- PDF → Images (300 DPI)
- Image preprocessing:
  - Grayscale conversion
  - Noise reduction
  - Contrast enhancement
  - Binarization
  - Sharpening
- Tesseract OCR extraction
- Confidence scoring
- Language detection

**OCR Output**:
```json
{
  "text": "Extracted text here...",
  "confidence": 0.96,
  "language": "eng",
  "quality": "high",
  "pages_processed": 5
}
```

### Stage 3: Auto-Categorization (~10s)
- **Tri-engine classification**:
  1. Keyword matching (30% weight)
  2. Embedding similarity (50% weight)
  3. Pattern matching (20% weight)
- 13 predefined categories
- Top 3 suggestions with confidence
- Match reasoning

**Categorization Output**:
```json
{
  "category": "invoice",
  "confidence": 0.89,
  "suggested_categories": [
    {"category": "invoice", "confidence": 0.89},
    {"category": "receipt", "confidence": 0.67},
    {"category": "statement", "confidence": 0.54}
  ],
  "reasoning": "Classified as 'invoice' based on strong keyword matches, high similarity to existing documents."
}
```

### Stage 4: Table Extraction (~15s)
- **For PDFs with tables only**
- Multi-engine approach:
  - Camelot (lattice + stream modes)
  - pdfplumber (fallback)
  - Tabula (Java-based, optional)
- Quality scoring per table
- CSV export
- Metadata extraction

**Table Output**:
```json
{
  "has_tables": true,
  "table_count": 2,
  "tables": [
    {
      "table_id": 1,
      "page": 1,
      "rows": 10,
      "columns": 5,
      "accuracy": 0.94,
      "data": [
        {"Item": "Widget A", "Qty": "100", "Price": "$50", ...},
        ...
      ]
    }
  ]
}
```

### Stage 5: Versioning (~5s)
- Initial version creation
- Metadata snapshot
- Change tracking setup
- Audit trail initialization

**Total Time**: ~65 seconds per document

---

## 📊 Monitoring Processing

### Real-Time Queue Dashboard

Access: `http://localhost:3000/documents/batch-upload` → "Processing Queue" tab

**Features**:
- Auto-refresh every 3 seconds
- Expandable batch details
- Per-file progress bars
- Duration tracking
- Error messages
- Retry buttons
- Delete options

**Status Indicators**:
- 🟡 **Pending** - Waiting in queue
- 🔵 **Processing** - Currently being processed
- 🟢 **Completed** - Successfully processed
- 🔴 **Failed** - Error occurred
- 🟠 **Partial** - Some files failed

### Celery Flower Dashboard

Access: `http://localhost:5555`

**Features**:
- Task lists (active, scheduled, completed)
- Worker status and utilization
- Task details and arguments
- Success/failure rates
- Execution time graphs
- Real-time updates

---

## 🐛 Troubleshooting

### Issue: OCR Not Working

**Symptoms**: Documents stuck in "processing" with OCR stage

**Solutions**:
1. Check Tesseract installation:
   ```bash
   tesseract --version
   # Should show version 4.0+
   ```

2. Verify Tesseract in PATH:
   ```bash
   which tesseract  # macOS/Linux
   where tesseract  # Windows
   ```

3. Check logs:
   ```bash
   # In Celery worker terminal
   # Look for "Tesseract not found" errors
   ```

4. Manual test:
   ```bash
   cd backend
   python -c "from app.services.ocr_service import OCRService; print(OCRService().check_tesseract())"
   ```

### Issue: Table Extraction Failing

**Symptoms**: `has_tables: false` for PDFs with tables

**Solutions**:
1. Check dependencies:
   ```bash
   pip list | grep -E "camelot|pdfplumber"
   ```

2. Verify Ghostscript (required for Camelot):
   ```bash
   gs --version
   # Install if missing: sudo apt-get install ghostscript
   ```

3. Try different extraction methods:
   ```python
   from app.services.table_extraction_service import TableExtractionService
   service = TableExtractionService()
   
   # Try each engine
   result = service.extract_tables_from_pdf("test.pdf", strategy="camelot")
   result = service.extract_tables_from_pdf("test.pdf", strategy="pdfplumber")
   ```

### Issue: Celery Worker Not Starting

**Symptoms**: "Consumer: Cannot connect to amqp://guest:**@127.0.0.1:5672//"

**Solutions**:
1. Check Redis is running:
   ```bash
   redis-cli ping
   # Should respond: PONG
   ```

2. Verify Redis URL in `.env`:
   ```
   REDIS_URL=redis://localhost:6379/0
   ```

3. Restart Redis:
   ```bash
   sudo systemctl restart redis  # Linux
   brew services restart redis   # macOS
   ```

### Issue: Upload Fails with 413 (Payload Too Large)

**Symptoms**: Large files rejected

**Solutions**:
1. Check file size (must be < 50 MB)
2. Increase Nginx limits (if using Nginx):
   ```nginx
   client_max_body_size 100M;
   ```
3. Increase Uvicorn limits (if applicable)

### Issue: Categories Not Auto-Assigned

**Symptoms**: Documents show "uncategorized"

**Solutions**:
1. Check embedding function:
   ```python
   from app.ai.embeddings import get_embedding_function
   fn = get_embedding_function()
   result = fn("test text")
   print(f"Embedding dimension: {len(result)}")
   ```

2. Verify document content exists:
   ```python
   # In psql
   SELECT id, content IS NOT NULL FROM documents WHERE auto_category IS NULL;
   ```

3. Manually trigger categorization:
   ```bash
   curl -X POST "http://localhost:8000/api/documents/{doc_id}/categorize"
   ```

---

## 🧪 Testing the System

### 1. Smoke Test OCR

```bash
cd backend
python -c "
from app.tasks.ocr_tasks import test_ocr_service
result = test_ocr_service.delay()
print(result.get())
"
```

### 2. Test Batch Upload

```bash
# Create test PDFs
mkdir test_docs
for i in {1..5}; do
  echo "Test document $i" > test_docs/doc$i.txt
done

# Upload via API
curl -X POST "http://localhost:8000/api/batch-upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  $(for f in test_docs/*; do echo "-F files=@$f "; done)
```

### 3. Test Auto-Categorization

```python
# backend/test_categorization.py
from app.services.categorization_service import CategorizationService
from app.database import SessionLocal

db = SessionLocal()
service = CategorizationService(db)

# Test invoice
invoice_text = """
INVOICE #12345
Date: 2026-11-14
Bill To: Acme Corp
Amount Due: $1,500.00
"""

result = service.categorize_document("test-id", invoice_text, {"filename": "invoice.pdf"})
print(f"Category: {result['category']}")
print(f"Confidence: {result['confidence']}")
print(f"Reasoning: {result['reasoning']}")
```

### 4. Test Table Extraction

```python
# backend/test_extraction.py
from app.services.table_extraction_service import TableExtractionService

service = TableExtractionService()
result = service.extract_tables_from_pdf("sample.pdf")

print(f"Tables found: {result['table_count']}")
print(f"Extraction method: {result['extraction_method']}")
print(f"Quality: {result['quality_score']}")
```

---

## 📈 Performance Tuning

### 1. Increase Celery Workers

```bash
# Run 4 workers in parallel
celery -A app.celery_app worker --concurrency=4 --loglevel=info
```

### 2. Optimize Redis

```bash
# In redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
```

### 3. Tune OCR for Speed

Edit `backend/app/services/ocr_service.py`:
```python
# Reduce DPI for faster processing (lower quality)
images = convert_from_path(pdf_path, dpi=200)  # Was 300

# Disable image enhancement
# Comment out: image = self._enhance_image(image)
```

### 4. Batch Processing Optimization

Edit `backend/app/celery_app.py`:
```python
# Increase task time limits
task_time_limit = 600       # 10 minutes (was 5)
task_soft_time_limit = 540  # 9 minutes (was 4)
```

---

## 🎓 Best Practices

### 1. Document Quality
- **Scan at 300+ DPI** for best OCR results
- **Ensure good lighting** for photos
- **Avoid skewed pages** (rotate before upload)
- **Use searchable PDFs** when possible (skip OCR)

### 2. File Organization
- **Use descriptive filenames** (`invoice_acme_2026-11.pdf`)
- **Group related docs** in same batch
- **Remove duplicates** before upload
- **Compress large files** (but keep readable)

### 3. Batch Sizes
- **10-50 files** - Optimal for real-time monitoring
- **50-100 files** - Large batches, check periodically
- **100+ files** - Split into multiple batches

### 4. Monitoring
- **Enable auto-refresh** in queue dashboard
- **Check Flower** for worker health
- **Review failed items** immediately
- **Retry failed uploads** after fixing issues

---

## 🔗 Additional Resources

- **Phase 1B Complete Guide**: `PHASE_1B_COMPLETE.md`
- **Implementation Roadmap**: `PREMIER_PROJECT_ROADMAP.md`
- **API Documentation**: `http://localhost:8000/docs`
- **Celery Monitoring**: `http://localhost:5555`

---

## 💡 Tips & Tricks

### Quick Commands

```bash
# Restart all services
pkill -f celery; pkill -f uvicorn; pkill -f "npm run dev"
# Then start again

# Clear Redis queue
redis-cli FLUSHDB

# Check queue sizes
redis-cli LLEN celery

# Monitor logs
tail -f celery.log

# Test OCR on sample file
python -c "from app.services.ocr_service import OCRService; \
           s=OCRService(); print(s.ocr_pdf_file('test.pdf'))"
```

### Keyboard Shortcuts in UI

- **Ctrl+U** - Open upload dialog
- **Ctrl+R** - Refresh queue
- **Esc** - Close modals
- **Tab** - Switch between Upload/Queue tabs

---

## 🎉 You're Ready!

Phase 1B Smart Document Processing is fully operational. Start uploading documents and watch the AI magic happen!

**Questions?** Check `PHASE_1B_COMPLETE.md` for technical details.

**Next Phase**: Advanced Search & Filtering (Phase 1C)

---

**Last Updated**: November 14, 2026  
**Version**: 1.1.0  
**Status**: Production Ready
