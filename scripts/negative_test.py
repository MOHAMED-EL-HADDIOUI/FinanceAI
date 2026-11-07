import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","backend"))
from app.core.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.DATABASE_URL)
for label,sql in [("empty","INSERT INTO answer_feedback(user_id,message_id) VALUES ((SELECT id FROM users LIMIT 1),'')"),("random uuid","INSERT INTO answer_feedback(user_id,message_id) VALUES ((SELECT id FROM users LIMIT 1),gen_random_uuid())")]:
    with e.connect() as c:
        try:
            c.execute(text(sql)); print(label,"UNEXPECTED OK")
        except Exception as ex:
            print(label,"rejected",type(ex).__name__); c.rollback()
