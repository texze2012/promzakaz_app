from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.security import get_current_user, require_roles

router = APIRouter(prefix="/api/clients", tags=["clients"])


def _next_client_code(db: Session) -> str:
    last = db.query(models.Client).order_by(models.Client.id.desc()).first()
    return f"C-{(last.id + 1 if last else 1):03d}"


def _to_read(client: models.Client) -> schemas.ClientRead:
    return schemas.ClientRead(
        id=client.id,
        code=client.code,
        name=client.name,
        phone=client.phone,
        email=client.email,
        address=client.address,
        comment=client.comment,
        created_at=client.created_at,
        orders_count=len(client.orders),
    )


@router.get("/", response_model=list[schemas.ClientRead])
def list_clients(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    clients = db.query(models.Client).order_by(models.Client.id.asc()).all()
    return [_to_read(client) for client in clients]


@router.post("/", response_model=schemas.ClientRead, status_code=status.HTTP_201_CREATED)
def create_client(
    payload: schemas.ClientCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("manager", "admin")),
):
    data = payload.model_dump()
    data["code"] = data.get("code") or _next_client_code(db)
    if db.query(models.Client).filter(models.Client.code == data["code"]).first():
        raise HTTPException(status_code=400, detail="Код клиента уже используется")
    client = models.Client(**data)
    db.add(client)
    db.flush()
    write_audit_log(db, user_id=user.id, action="create", entity="client", entity_id=client.id)
    db.commit()
    db.refresh(client)
    return _to_read(client)


@router.get("/{client_id}", response_model=schemas.ClientRead)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    client = db.query(models.Client).filter(models.Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    return _to_read(client)
