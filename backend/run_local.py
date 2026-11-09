import os
os.environ.setdefault('DATABASE_URL','sqlite:///./financeai_local.db')
os.environ.setdefault('EMBEDDING_PROVIDER','hash')
os.environ.setdefault('LLM_PROVIDER','none')
os.environ.setdefault('JWT_SECRET','local-dev-secret-32-bytes-minimum!!')
import uvicorn
uvicorn.run('app.main:app', host='127.0.0.1', port=8001)
