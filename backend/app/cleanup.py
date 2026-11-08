import datetime

from app.models import Document


def cleanup_stuck(db):
    cutoff=datetime.datetime.utcnow()-datetime.timedelta(minutes=30)
    n=db.query(Document).filter(Document.processing_status=="processing",Document.created_at<cutoff).update({"processing_status":"failed"})
    db.commit(); return n
