"""
Celery configuration for FinanceAI
Handles async document processing tasks
"""
from celery import Celery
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

# Celery configuration
celery_app.conf.update(
    # Task execution
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task routing
    task_routes={
        "app.tasks.ocr_tasks.*": {"queue": "ocr"},
        "app.tasks.extraction_tasks.*": {"queue": "extraction"},
        "app.tasks.categorization_tasks.*": {"queue": "default"},
        "app.tasks.document_tasks.process_batch_upload": {"queue": "default"},
    },
    
    # Task priorities (1=lowest, 10=highest)
    task_queue_max_priority=10,
    task_default_priority=5,
    
    # Result backend
    result_expires=3600,  # 1 hour
    result_backend_transport_options={"master_name": "mymaster"},
    
    # Worker configuration
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    
    # Task retry configuration
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=300,  # 5 minutes hard limit
    task_soft_time_limit=240,  # 4 minutes soft limit
    
    # Broker configuration
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=10,
)

# Define queues with priorities
celery_app.conf.task_queues = (
    Queue("default", Exchange("default"), routing_key="default", priority=5),
    Queue("ocr", Exchange("ocr"), routing_key="ocr", priority=7),
    Queue("extraction", Exchange("extraction"), routing_key="extraction", priority=6),
)

# Task annotations (for priority override)
celery_app.conf.task_annotations = {
    "app.tasks.ocr_tasks.ocr_document_task": {"priority": 8},
    "app.tasks.extraction_tasks.extract_tables_task": {"priority": 7},
    "app.tasks.document_tasks.process_single_document": {"priority": 6},
}

if __name__ == "__main__":
    celery_app.start()
