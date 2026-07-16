from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.security import get_current_user, require_roles

router = APIRouter(prefix="/api/orders/{order_id}/stages", tags=["stages"])

STAGE_STATUSES = {"planned", "in_progress", "completed"}


@router.get("/", response_model=list[schemas.ProductionStageRead])
def list_stages(
    order_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    if not db.query(models.Order).filter(models.Order.id == order_id).first():
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return (
        db.query(models.ProductionStage)
        .filter(models.ProductionStage.order_id == order_id)
        .order_by(models.ProductionStage.sort_order.asc())
        .all()
    )


@router.post("/", response_model=schemas.ProductionStageRead, status_code=status.HTTP_201_CREATED)
def create_stage(
    order_id: int,
    payload: schemas.ProductionStageCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("manager", "master", "admin")),
):
    if not db.query(models.Order).filter(models.Order.id == order_id).first():
        raise HTTPException(status_code=404, detail="Заказ не найден")
    stage = models.ProductionStage(order_id=order_id, **payload.model_dump())
    db.add(stage)
    db.flush()
    write_audit_log(
        db,
        user_id=user.id,
        order_id=order_id,
        action="create",
        entity="production_stage",
        entity_id=stage.id,
    )
    db.commit()
    db.refresh(stage)
    return stage


@router.patch("/{stage_id}", response_model=schemas.ProductionStageRead)
def update_stage(
    order_id: int,
    stage_id: int,
    payload: schemas.ProductionStageUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("master", "admin")),
):
    if payload.status not in STAGE_STATUSES:
        raise HTTPException(status_code=400, detail="Недопустимый статус этапа")
    stage = (
        db.query(models.ProductionStage)
        .filter(models.ProductionStage.id == stage_id, models.ProductionStage.order_id == order_id)
        .first()
    )
    if not stage:
        raise HTTPException(status_code=404, detail="Этап не найден")

    stage.status = payload.status
    stage.comment = payload.comment
    stage.completed_at = datetime.utcnow() if payload.status == "completed" else None
    write_audit_log(
        db,
        user_id=user.id,
        order_id=order_id,
        action="change_stage_status",
        entity="production_stage",
        entity_id=stage.id,
        details={"status": payload.status},
    )
    db.commit()
    db.refresh(stage)
    return stage
