from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.security import get_current_user, require_roles

router = APIRouter(prefix="/api/materials", tags=["materials"])


def _next_material_code(db: Session) -> str:
    last = db.query(models.Material).order_by(models.Material.id.desc()).first()
    return f"MAT-{(last.id + 1 if last else 1):03d}"


@router.get("/", response_model=list[schemas.MaterialRead])
def list_materials(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    return db.query(models.Material).order_by(models.Material.id.asc()).all()


@router.post("/", response_model=schemas.MaterialRead, status_code=status.HTTP_201_CREATED)
def create_material(
    payload: schemas.MaterialCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("warehouse", "admin")),
):
    data = payload.model_dump()
    data["code"] = data.get("code") or _next_material_code(db)
    if db.query(models.Material).filter(models.Material.code == data["code"]).first():
        raise HTTPException(status_code=400, detail="Код материала уже используется")
    material = models.Material(**data)
    db.add(material)
    db.flush()
    write_audit_log(db, user_id=user.id, action="create", entity="material", entity_id=material.id)
    db.commit()
    db.refresh(material)
    return material


@router.get("/{material_id}", response_model=schemas.MaterialRead)
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    material = db.query(models.Material).filter(models.Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Материал не найден")
    return material


@router.patch("/{material_id}/stock", response_model=schemas.MaterialRead)
def update_material_stock(
    material_id: int,
    quantity_available: float,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("warehouse", "admin")),
):
    if quantity_available < 0:
        raise HTTPException(status_code=400, detail="Остаток не может быть отрицательным")
    material = db.query(models.Material).filter(models.Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Материал не найден")
    material.quantity_available = quantity_available
    write_audit_log(
        db,
        user_id=user.id,
        action="update_stock",
        entity="material",
        entity_id=material.id,
        details={"quantity_available": quantity_available},
    )
    db.commit()
    db.refresh(material)
    return material
