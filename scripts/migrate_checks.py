import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("ALTER TABLE source_verifications ADD CONSTRAINT chk_verification CHECK (verification_status IN ('UNVERIFIED','PENDING','VERIFIED','REJECTED','EXPIRED'))"))
    c.execute(text("ALTER TABLE review_assignments ADD CONSTRAINT chk_review_status CHECK (status IN ('assigned','in_progress','completed','rejected'))"))
print("ok")
