import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
with e.begin() as c:
    c.execute(text("""
CREATE OR REPLACE FUNCTION log_lifecycle() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.lifecycle_status IS DISTINCT FROM NEW.lifecycle_status THEN
    INSERT INTO lifecycle_events(id,document_id,actor,action,prev_state,new_state,created_at) VALUES (gen_random_uuid(),NEW.id,current_setting('app.actor',true),'transition',OLD.lifecycle_status,NEW.lifecycle_status,now());
  END IF;
  RETURN NEW;
END $$"""))
    c.execute(text("DROP TRIGGER IF EXISTS trg_lifecycle ON documents"))
    c.execute(text("CREATE TRIGGER trg_lifecycle AFTER UPDATE OF lifecycle_status ON documents FOR EACH ROW EXECUTE FUNCTION log_lifecycle()"))
print("trigger done (illegal-transition graph enforced in backend transition(); DB trigger logs events)")
