
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.activity_service import record_activity
from app.core.database import get_db
from app.core.dependencies import current_user
from app.servicelayer.auth_service import change_password as svc_change_pw
from app.servicelayer.auth_service import login as svc_login
from app.servicelayer.auth_service import logout_all as svc_logout_all
from app.servicelayer.auth_service import refresh as svc_refresh
from app.servicelayer.auth_service import register as svc_register

router = APIRouter()

class RegisterReq(BaseModel): email: str; password: str; tenant_id: str | None = None
class LoginReq(BaseModel): email: str; password: str
class ForgotReq(BaseModel): email: str
class ChangePwReq(BaseModel): current_password: str; new_password: str

@router.post("/api/v1/auth/register")
def register(body: RegisterReq, db: Session = Depends(get_db)):
    return svc_register(db, body.email, body.password, body.tenant_id)

@router.post("/api/v1/auth/session")
def login(body: LoginReq, response: Response, db: Session = Depends(get_db)):
    return svc_login(db, body.email, body.password, response)

@router.post("/api/v1/auth/forgot")
def forgot(body: ForgotReq, db: Session = Depends(get_db)):
    record_activity(db, "", "", "auth.password_reset_requested", "AUTH", "RESET_REQUEST"); db.commit()
    return {"detail": "If the account exists, the password reset request has been received and logged."}

@router.post("/api/v1/auth/refresh")
def refresh(response: Response, request: Request, db: Session = Depends(get_db)):
    tok = request.cookies.get("financeai_refresh")
    if not tok:
        raise HTTPException(401, "Missing refresh token")
    return svc_refresh(db, tok, response)

@router.post("/api/v1/auth/logout")
def logout(response: Response, u=Depends(current_user), db: Session = Depends(get_db)):
    response.delete_cookie("financeai_access", path="/", samesite="lax")
    response.delete_cookie("financeai_refresh", path="/", samesite="lax")
    response.delete_cookie("financeai_csrf", path="/", samesite="lax")
    return svc_logout_all(db, u)

@router.post("/api/v1/auth/change-password")
def change_password(body: ChangePwReq, u=Depends(current_user), db: Session = Depends(get_db)):
    return svc_change_pw(db, u, body.current_password, body.new_password)

@router.get("/api/v1/auth/me")
def me(u=Depends(current_user)):
    return {"id": u.id, "email": u.email, "role": u.role, "tenant_id": getattr(u, "tenant_id", "default")}

