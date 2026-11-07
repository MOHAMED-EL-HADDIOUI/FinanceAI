import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("""
CREATE OR REPLACE FUNCTION log_lifecycle() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE allowed boolean := (OLD.lifecycle_status,NEW.lifecycle_status) IN (
 ('draft','under_review'),('under_review','validated'),('under_review','rejected'),('under_review','draft'),
 ('validated','in_force'),('validated','under_review'),('rejected','draft'),
 ('in_force','superseded'),('in_force','withdrawn'));
BEGIN
  IF OLD.lifecycle_status IS DISTINCT FROM NEW.lifecycle_status THEN
    IF NOT allowed AND current_setting('app.actor',true) IS DISTINCT FROM 'migration' THEN RAISE EXCEPTION 'illegal lifecycle transition % -> %',OLD.lifecycle_status,NEW.lifecycle_status; END IF;
    INSERT INTO lifecycle_events(id,document_id,actor,action,prev_state,new_state,created_at) VALUES (gen_random_uuid(),NEW.id,COALESCE(NULLIF(current_setting('app.actor',true),''),'unknown'),'transition',OLD.lifecycle_status,NEW.lifecycle_status,now());
  END IF;
  RETURN NEW;
END $$"""))
print("graph enforced: draft->under_review; under_review->validated/rejected/draft; validated->in_force/under_review; rejected->draft; in_force->superseded/withdrawn; superseded/withdrawn terminal")
# negative tests rolled back
with e.connect() as c:
    for old,new in [("in_force","draft"),("withdrawn","in_force")]:
        try:
            c.execute(text(f"UPDATE documents SET lifecycle_status='{new}' WHERE lifecycle_status='{old}'"))
            print(old,"->",new,"UNEXPECTED OK")
        except Exception as ex: print(old,"->",new,"rejected"); c.rollback()
    c.execute(text("UPDATE documents SET lifecycle_status='under_review' WHERE lifecycle_status='draft'"))
    c.execute(text("SELECT set_config('app.actor','tester',true)"))
    c.execute(text("UPDATE documents SET lifecycle_status='validated' WHERE lifecycle_status='under_review'"))
    print("legal count", c.execute(text("SELECT count(*) FROM lifecycle_events WHERE actor='unknown'")).scalar())
    c.rollback()
