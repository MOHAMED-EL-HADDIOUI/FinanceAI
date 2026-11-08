"""Safe error envelope + global handlers (no stack/schema leak in prod)."""
import traceback

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.core.config import settings


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_handler(request: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail, "request_id": getattr(request.state, "request_id", None)})

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        rid = getattr(request.state, "request_id", None)
        if settings.ENV != "production":
            detail = str(exc)[:300]
            tb = traceback.format_exc()[-800:]
            return JSONResponse(status_code=500, content={"error": detail, "trace": tb, "request_id": rid})
        return JSONResponse(status_code=500, content={"error": "Internal server error", "request_id": rid})
