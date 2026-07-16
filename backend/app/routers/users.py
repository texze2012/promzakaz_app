from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.security import get_current_user, hash_password, require_roles

router = APIRouter(prefix="/api/users", tags=["users"])


def _to_read(user: models.User) -> schemas.UserRead:
    return schemas.UserRead(
        id=user.id,
        login=user.login,
        full_name=user.full_name,
        email=user.email,
        role=user.role.name,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


@router.get("/", response_model=list[schemas.UserRead])
def list_users(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    users = db.query(models.User).order_by(models.User.id.asc()).all()
    return [_to_read(user) for user in users]


@router.post("/", response_model=schemas.UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin")),
):
    if db.query(models.User).filter(models.User.login == payload.login).first():
        raise HTTPException(status_code=400, detail="Логин уже используется")
    role = db.query(models.Role).filter(models.Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail="Роль не найдена")

    user = models.User(
        login=payload.login,
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role_id=role.id,
    )
    db.add(user)
    db.flush()
    write_audit_log(
        db,
        user_id=current_user.id,
        action="create",
        entity="user",
        entity_id=user.id,
        details={"login": user.login, "role": role.name},
    )
    db.commit()
    db.refresh(user)
    return _to_read(user)
