"""
Celery configuration for FinanceAI
Handles async document processing tasks
Phase 1 - Production-grade configuration
"""
from celery import Celery
from celery.schedules import crontab
from kombu import Exchange, Queue
import os

# Redis connection
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Initialize Celery
celery_app = Celery(
    "financeai",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "app.tasks.document_tasks",
        "app.tasks.ocr_tasks",
        "app.tasks.extraction_tasks",
        "app.tasks.categorization_tasks",
    ]
)

# Celery configuration - Production-grade reliability
celery_app.conf.update(
    # Task execution
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Reliability: Acknowledge AFTER task completes (not when started)
    task_acks_late=True,
    task_reject_on_worker_lost=True,  # Requeue if worker dies
    
    # Time limits
    task_time_limit=300,  # 5 minutes hard limit
    task_soft_time_limit=240,  # 4 minutes soft limit (raises SoftTimeLimitExceeded)
    
    # Retry configuration with exponential backoff
    task_default_retry_delay=60,  # 1 min between retries
    task_max_retries=3,
    task_autoretry_for=(Exception,),  # Auto-retry on any exception
    task_retry_backoff=True,  # Exponential backoff: 60s, 120s, 240s
    task_retry_backoff_max=600,  # Max 10 min between retries
    task_retry_jitter=True,  # Add random jitter to avoid thundering herd
    
    # Task routing
    task_routes={
        "app.tasks.ocr_tasks.*": {"queue": "ocr"},
        "app.tasks.extraction_tasks.*": {"queue": "extraction"},
        "app.tasks.categorization_tasks.*": {"queue": "default"},
        "app.tasks.document_tasks.process_batch_upload": {"queue": "default"},
        "app.tasks.document_tasks.process_document_async": {"queue": "documents"},
    },
    
    # Task priorities (1=lowest, 10=highest)
    task_queue_max_priority=10,
    task_default_priority=5,
    
    # Result backend
    result_expires=3600,  # 1 hour
    result_compression="gzip",
    result_backend_transport_options={"master_name": "mymaster"},
    
    # Worker configuration
    worker_prefetch_multiplier=1,  # Don't prefetch (better for long tasks)
    worker_max_tasks_per_child=1000,  # Restart after N tasks (prevent memory leaks)
    worker_disable_rate_limits=False,
    
    # Monitoring
    worker_send_task_events=True,
    task_send_sent_event=True,
    
    # Broker configuration
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=10,
)

# Define queues with priorities
celery_app.conf.task_queues = (
    Queue("default", Exchange("default"), routing_key="default", priority=5),
    Queue("documents", Exchange("documents"), routing_key="documents", priority=6),
    Queue("ocr", Exchange("ocr"), routing_key="ocr", priority=7),
    Queue("extraction", Exchange("extraction"), routing_key="extraction", priority=6),
)

# Task annotations (for priority override)
celery_app.conf.task_annotations = {
    "app.tasks.ocr_tasks.ocr_document_task": {"priority": 8},
    "app.tasks.extraction_tasks.extract_tables_task": {"priority": 7},
    "app.tasks.document_tasks.process_single_document": {"priority": 6},
}

# Periodic tasks (Celery Beat schedule)
celery_app.conf.beat_schedule = {
    "cleanup-expired-batches": {
        "task": "app.tasks.document_tasks.cleanup_expired_batches",
        "schedule": crontab(hour=2, minute=0),  # Daily at 2 AM
    },
    "cleanup-failed-tasks": {
        "task": "app.tasks.document_tasks.cleanup_failed_tasks",
        "schedule": crontab(hour=3, minute=0),  # Daily at 3 AM
    },
}

# Health check task
@celery_app.task(bind=True, name="app.celery.health_check")
def health_check(self):
    """Health check task for monitoring"""
    return {
        "status": "healthy", 
        "worker_id": self.request.id,
        "queue": self.request.delivery_info.get("routing_key")
    }

if __name__ == "__main__":
    celery_app.start()
