from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=schemas.LoginResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.login == payload.login).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный логин или пароль")

    user.last_login_at = datetime.utcnow()
    write_audit_log(
        db,
        user_id=user.id,
        action="login",
        entity="user",
        entity_id=user.id,
        details={"login": user.login},
    )
    db.commit()

    return schemas.LoginResponse(
        access_token=create_access_token(user),
        user=schemas.AuthUser(
            id=user.id,
            login=user.login,
            full_name=user.full_name,
            role=user.role.name,
        ),
    )


@router.get("/me", response_model=schemas.AuthUser)
def me(user: models.User = Depends(get_current_user)):
    return schemas.AuthUser(id=user.id, login=user.login, full_name=user.full_name, role=user.role.name)
