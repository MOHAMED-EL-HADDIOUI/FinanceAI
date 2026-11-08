import datetime

from app.models import ActivityEvent


def retention_dry_run(db,days=365):
    cutoff=datetime.datetime.utcnow()-datetime.timedelta(days=days)
    return {"eligible":db.query(ActivityEvent).filter(ActivityEvent.occurred_at<cutoff).count(),"days":days,"dry_run":True,"note":"audit events never auto-deleted"}
def retention_execute(db,days=365):
    cutoff=datetime.datetime.utcnow()-datetime.timedelta(days=days)
    n=db.query(ActivityEvent).filter(ActivityEvent.occurred_at<cutoff).delete(synchronize_session=False); db.commit()
    return {"deleted":n,"days":days,"dry_run":False}
